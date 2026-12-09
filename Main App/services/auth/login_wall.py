from pathlib import Path
import streamlit as st
from services.persistence.exercise_repository import get_or_create_user


_DEMO_VIDEO_PATH = (
    Path(__file__).resolve().parent.parent.parent.parent / "LandingPage" / "videos" / "video.mp4"
)


def render_login_wall():
    if st.session_state.get("user_id") is not None:
        return True
    
    st.title("🏋️‍♂️ AI Real-time GYM Trainer")
    st.markdown("### Welcome! Please enter a username to start.")

    with st.form("login_form", clear_on_submit=False):
        username = st.text_input("Name (unique)", placeholder="unique name e.g. harshdhiman")
        submit_button = st.form_submit_button("Start Session", width="stretch")

    if _DEMO_VIDEO_PATH.exists():
        with st.expander("🎬 Watch Demo Video", expanded=False):
            st.video(str(_DEMO_VIDEO_PATH))

    if submit_button:
        username = (username or "").strip()
        if not username:
            st.error("Name cannot be empty.")
            return False
        
        user = get_or_create_user(username)
    
        st.session_state["user_id"] = user["id"]
        st.session_state["username"] = user["username"]

        st.rerun()

    return False
