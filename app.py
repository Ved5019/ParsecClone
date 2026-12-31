import secrets
import string
import streamlit as st

st.set_page_config(page_title="ScreenShare", page_icon="🖥️", layout="centered")

DEFAULT_SIGNALING_URL = "http://localhost:5001"
try:
    SIGNALING_URL = st.secrets.get("SIGNALING_URL", DEFAULT_SIGNALING_URL).rstrip("/")
except Exception:
    SIGNALING_URL = DEFAULT_SIGNALING_URL

st.markdown("""
<style>
.stApp { background: #0b1020; color: #fff; }
.block-container { max-width: 850px; padding-top: 2.5rem; }
.hero { text-align:center; padding: 18px 0 28px; }
.hero h1 { color:#8294ff; font-size: clamp(2.2rem, 6vw, 3.2rem); }
.hero p { color:#aab5cd; }
.room-card {
  background:#151e33; border:1px solid #293653; border-radius:15px;
  padding:24px; text-align:center; margin:16px 0;
}
.stButton button { background:#7286ff; color:white; border:0;
  border-radius:9px; min-height:44px; font-weight:700; }
.hint { color:#aab5cd; font-size:0.9rem; }
</style>
""", unsafe_allow_html=True)

if "room_code" not in st.session_state:
    st.session_state.room_code = ""

def generate_code():
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(10))

st.markdown("""
<div class="hero">
  <h1>🖥️ ScreenShare</h1>
  <p>Your private screen-sharing room for up to three people</p>
</div>
""", unsafe_allow_html=True)

st.markdown("## Create a private meeting")
if st.button("➕ Create New Room", use_container_width=True):
    st.session_state.room_code = generate_code()
    st.rerun()

if st.session_state.room_code:
    code = st.session_state.room_code
    host_url = f"{SIGNALING_URL}/room/{code}?mode=host"
    viewer_url = f"{SIGNALING_URL}/room/{code}?mode=join"

    st.markdown(f"""
    <div class="room-card">
      <p>Your meeting code</p>
      <h1 style="color:#8294ff; letter-spacing:5px">{code}</h1>
      <p>Share the viewer link with up to two other people.</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### Start your meeting")
    st.link_button("🖥️ Open Meeting as Host", host_url, use_container_width=True)

    st.markdown("### Invite your friends")
    st.code(viewer_url, language="text")
    st.link_button("🔗 Open Viewer Link", viewer_url, use_container_width=True)
    st.caption("Open the host link first. Other participants can then use the viewer link.")

    if st.button("Create Another Meeting", use_container_width=True):
        st.session_state.room_code = ""
        st.rerun()

st.divider()
st.markdown("""
### Included
- Screen sharing from multiple participants
- Up to three people in one room
- Live group text chat
- Participant tiles and join/leave updates
- Start, stop and restart screen sharing

**Note:** This app shares screen video only. Microphone, webcam and screen audio are not included.
Only send the room link to people you trust.
""")
st.caption("ScreenShare Private Edition")
