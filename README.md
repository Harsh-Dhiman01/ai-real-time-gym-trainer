# AI Real-Time Gym Coach (Apna AI Coach)

**Author:** Harsh Dhiman

Real-time pose detection and proactive AI voice coaching using **MediaPipe Pose Landmarker**, **OpenCV**, **Streamlit-WebRTC**, **Groq LLM** (`openai/gpt-oss-20b`), **gTTS**, and **SQLite**.

## Deploy on Streamlit Community Cloud

1. Push this repository to GitHub (`.gitignore` excludes `.venv/`, `.env`, `secrets.toml`, and `*.db`).
2. Go to [share.streamlit.io](https://share.streamlit.io/) and click **Create app**.
3. Select your repository, branch (`main`), and set **Main file path** to:
   ```text
   Main App/main.py
   ```
4. Open **Advanced settings** → choose **Python 3.11** and add your secret:
   ```toml
   GROQ_API_KEY = "your_groq_api_key_here"
   ```
5. Click **Deploy!**.

## Run Locally

```powershell
cd "Main App"
.\.venv\Scripts\Activate.ps1
streamlit run main.py --server.port 8501
```
