import os
import re
from groq import NotFoundError
from services.config.workout_config import PROMPT


DEFAULT_GROQ_MODELS = [
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
]

_FALLBACK_CUES = {
    "English": {
        "workout_started": "Let's go! Stay focused and keep your form tight.",
        "set_completed": "Great set! Take a quick breather and stay locked in.",
        "workout_completed": "Awesome work today! You crushed the session.",
        "no_pose_detected": "Step back slightly so your full body stays in frame.",
        "test_voice": "Apna AI Coach is ready! Keep your form clean and crush every rep.",
    },
    "Hinglish": {
        "workout_started": "Chalo shuru karte hain! Form tight rakho aur har rep par focus karo.",
        "set_completed": "Shabash, zabardast set! Thoda saans lo aur agle set ke liye ready raho.",
        "workout_completed": "Kamaal kar diya! Aaj ka workout complete ho gaya, great job!",
        "no_pose_detected": "Thoda peeche hato taaki aapki poori body camera frame mein dikhe.",
        "test_voice": "Apna AI Coach ready hai! Back straight rakho aur har rep solid maaro.",
    },
}

_HINGLISH_ISSUE_HINTS = {
    "not deep enough": "Thoda aur neeche jao squat mein, depth poori karo!",
    "leaning too far forward": "Aage mat jhuko, chest up aur back straight rakho!",
    "body is not straight": "Body bilkul seedhi rakho, plank position tight karo!",
    "hips are sagging": "Hips neeche gir rahe hain, core tight karke upar rakho!",
    "hips are too high": "Hips thode neeche lao taaki body straight line mein rahe!",
    "swinging their torso": "Body mat hilao, bilkul still rehkar dumbbell curl karo!",
    "elbow is drifting": "Elbow ko apni side se chipka kar rakho, bahar mat jaane do!",
    "arching their lower back": "Lower back zyada arch ho rahi hai, core tight rakho!",
    "Slight back arch": "Core brace karo aur back neutral rakho press karte waqt!",
    "losing balance": "Balance sambhalo, dono pair hip-width par rakho!",
    "No pose detected": "Thoda peeche hato taaki poori body camera mein dikhe!",
}


class LLMCoach:
    """Generates short real-time coaching cues using Groq chat completions or local fallbacks."""

    def __init__(self, groq_client=None, model: str | None = None):
        self.client = groq_client
        self.history = []
        self.system_prompt = PROMPT
        configured = (model or os.environ.get("GROQ_MODEL", "")).strip()
        candidates = [configured, *DEFAULT_GROQ_MODELS] if configured else list(DEFAULT_GROQ_MODELS)
        self.models = list(dict.fromkeys(m for m in candidates if m))

    @staticmethod
    def _clean_response(content: str | None) -> str:
        if not content:
            return ""
        cleaned = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL)
        return cleaned.strip()

    def _discover_fallback_model(self, excluded: set[str]) -> str | None:
        if not self.client:
            return None
        try:
            models_resp = self.client.models.list()
            for m in getattr(models_resp, "data", []) or []:
                mid = getattr(m, "id", "")
                lowered = mid.lower()
                if not mid or mid in excluded:
                    continue
                if any(skip in lowered for skip in ("whisper", "tts", "guard", "safeguard", "embed")):
                    continue
                return mid
        except Exception:
            return None
        return None

    @staticmethod
    def _fallback_cue(event: str, issue: str | None, language: str) -> str:
        lang_key = "Hinglish" if language == "Hinglish" else "English"
        if issue:
            if lang_key == "Hinglish":
                for needle, cue in _HINGLISH_ISSUE_HINTS.items():
                    if needle.lower() in issue.lower():
                        return cue
            return issue
        cues = _FALLBACK_CUES[lang_key]
        default_msg = "Har rep control ke saath maaro, you got this!" if lang_key == "Hinglish" else "Keep going, stay controlled on every rep!"
        return cues.get(event, default_msg)

    def give_feedback(self, event, issue, language="English"):
        if not self.client:
            return self._fallback_cue(event, issue, language)

        lang_instruction = (
            "\n\n### Language Mode\nRespond in natural conversational Hinglish "
            "(Hindi written in Roman/English script, e.g., 'Thoda aur neeche jao, back straight rakho!')."
            if language == "Hinglish"
            else ""
        )

        prompt = f"Event: {event}"
        if issue:
            prompt += f" Form Issue: {issue}"

        messages = [
            {"role": "system", "content": self.system_prompt + lang_instruction},
            *self.history[-10:],
            {"role": "user", "content": prompt},
        ]

        tried: set[str] = set()
        candidates = list(self.models)

        idx = 0
        while idx < len(candidates):
            model_name = candidates[idx]
            idx += 1
            if model_name in tried:
                continue
            tried.add(model_name)

            try:
                response = self.client.chat.completions.create(
                    model=model_name,
                    messages=messages,
                    temperature=0.4,
                )
                text = self._clean_response(response.choices[0].message.content)
                if text:
                    self.models = [model_name, *[m for m in self.models if m != model_name]]
                    self.history.append({"role": "user", "content": prompt})
                    self.history.append({"role": "assistant", "content": text})
                    self.history = self.history[-10:]
                    return text
            except NotFoundError:
                if idx >= len(candidates):
                    discovered = self._discover_fallback_model(tried)
                    if discovered:
                        candidates.append(discovered)
                continue
            except Exception:
                break

        return self._fallback_cue(event, issue, language)
