import streamlit as st

import store


def _login(user: dict | None) -> None:
    st.session_state["user"] = user
    st.rerun()


def render() -> None:
    _, mid, _ = st.columns([1, 1.3, 1])
    with mid:
        st.markdown('<div style="height:2rem"></div><div class="authbrand">WasteLens <em>AI</em>'
                    '</div><div class="authsub">Sort waste smarter, one photo at a time.</div>',
                    unsafe_allow_html=True)
        with st.container(border=True, key="authcard"):
            t_in, t_new = st.tabs(["Sign in", "Create account"])
            with t_in, st.form("signin", border=False):
                u = st.text_input("Username")
                p = st.text_input("Password", type="password")
                if st.form_submit_button("Sign in", type="primary", use_container_width=True):
                    user = store.verify_user(u, p)
                    if user:
                        _login(user)
                    st.error("Wrong username or password.")
            with t_new, st.form("signup", border=False):
                u2 = st.text_input("Choose a username")
                p2 = st.text_input("Choose a password", type="password")
                p3 = st.text_input("Repeat the password", type="password")
                if st.form_submit_button("Create account", type="primary",
                                         use_container_width=True):
                    if p2 != p3:
                        st.error("The passwords don't match.")
                    else:
                        user, msg = store.create_user(u2, p2)
                        if user:
                            _login(user)
                        st.error(msg)
            a, b = st.columns(2)
            if a.button("Demo account", use_container_width=True):
                _login(store.demo_login())
            if b.button("Continue as guest", use_container_width=True):
                _login({"id": None, "username": "Guest"})
        st.caption("Guests can classify, quiz and chat, but nothing is saved.")
