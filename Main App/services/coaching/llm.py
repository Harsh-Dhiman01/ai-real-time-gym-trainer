import os
import re
from groq import NotFoundError
from services.config.workout_config import PROMPT


DEFAULT_GROQ_MODELS = [
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
]

_FALLBACK_CUES = {
    "workout_started": "Let's go! Stay focused and keep your form tight.",
    "set_completed": "Great set! Take a quick breather and stay locked in.",
    "workout_completed": "Awesome work today! You crushed the session.",
    "no_pose_detected": "Step back slightly so your full body stays in frame.",
}


class LLMCoach:
    """Generates short real-time coaching cues using Groq chat completions."""

    def __init__(self, groq_client, model: str | None = None):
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

    def give_feedback(self, event, issue):
        prompt = f"Event: {event}"
        if issue:
            prompt += f" Form Issue: {issue}"

        messages = [
            {"role": "system", "content": self.system_prompt},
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

        if issue:
            return issue
        return _FALLBACK_CUES.get(event, "Keep going, stay controlled on every rep!")

    