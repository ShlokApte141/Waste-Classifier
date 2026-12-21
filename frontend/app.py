import html
from pathlib import Path

import streamlit as st

import auth

st.set_page_config(page_title="WasteLens AI", page_icon="♻️", layout="wide",
                   initial_sidebar_state="expanded",
                   menu_items={"Get help": None, "Report a bug": None, "About": None})
st.markdown(f"<style>{Path(__file__).with_name('style.css').read_text()}</style>",
            unsafe_allow_html=True)

user = st.session_state.get("user")
if not user:
    auth.render()
    st.stop()

pages = [
    st.Page("views/dashboard.py", title="Dashboard", icon=":material/dashboard:", default=True),
    st.Page("views/classifier.py", title="Classifier", icon=":material/photo_camera:"),
    st.Page("views/assistant.py", title="AI Assistant", icon=":material/smart_toy:"),
    st.Page("views/history.py", title="History", icon=":material/history:"),
    st.Page("views/logbook.py", title="Sorting Logbook", icon=":material/menu_book:"),
    st.Page("views/quiz.py", title="Sorting Quiz", icon=":material/quiz:"),
]
nav = st.navigation(pages, position="hidden")

guest = user["id"] is None
with st.sidebar:
    st.markdown('<div class="logo"><div class="mark">♻</div><div><b>WasteLens<span>AI</span></b>'
                '<small>Waste sorting intelligence</small></div></div>'
                '<div class="menu-l">MAIN MENU</div>', unsafe_allow_html=True)
    for page in pages:
        st.page_link(page, use_container_width=True)
    st.markdown('<div class="sbsep"></div>'
                f'<div class="sblabel">{"Guest session" if guest else "Signed in as"}</div>'
                f'<div class="userchip"><i></i>{html.escape(user["username"])}</div>',
                unsafe_allow_html=True)
    if st.button("Leave guest mode" if guest else "Sign out", use_container_width=True):
        st.session_state.clear()
        st.rerun()
    st.markdown('<div class="sbfoot">WasteLens AI © 2026</div>', unsafe_allow_html=True)

nav.run()
