import streamlit as st

import chat
import ui

user = st.session_state["user"]
uid = user["id"]
st.markdown(ui.title("AI Assistant", "Waste-sorting advisor powered by Google Gemini"),
            unsafe_allow_html=True)

problem = chat.status()
online = problem is None
st.markdown(
    '<div class="agent"><div class="avatar">♻</div><div class="agent-t"><b>WasteLens Assistant '
    '<span class="chipb">GENAI</span></b><span>Knows your current prediction, your history and '
    'the dataset notes</span></div>'
    f'<span class="status {"ok" if online else "off"}"><i></i>'
    f'{"Gemini online" if online else "Gemini off"}</span>'
    f'<span class="modelchip">{chat.MODEL}</span></div>', unsafe_allow_html=True)
if problem:
    st.warning(problem)
    st.stop()

cur = st.session_state.get("current")
if cur and "error" in cur["result"]:
    cur = None
if cur and not st.session_state.get("ctx_off"):
    r = cur["result"]
    c1, c2 = st.columns([9, 1.3], vertical_alignment="center")
    c1.markdown(f'<div class="ctx"><b>Active diagnosis context:</b> {cur["name"]} → '
                f'{r["label"]} ({r["confidence"] * 100:.1f}% confidence)</div>',
                unsafe_allow_html=True)
    if c2.button("Remove", key="ctx_rm", use_container_width=True):
        st.session_state["ctx_off"] = True
        st.rerun()
else:
    cur = None

CHIPS = ["Why might this result be wrong?", "How do I dispose of it?",
         "Summarise my history", "What are this model's weak spots?"]
msgs = st.session_state.setdefault("chat", [])
pending = st.session_state.pop("chat_seed", None)
for col, text in zip(st.columns(len(CHIPS)), CHIPS):
    if col.button(text, key=text, use_container_width=True):
        pending = text

AV = {"user": ":material/person:", "assistant": ":material/smart_toy:"}
for m in msgs:
    with st.chat_message(m["role"], avatar=AV[m["role"]]):
        st.markdown(m["content"])

prompt = st.chat_input("Ask about a result, bin rules or your history") or pending
if prompt:
    msgs.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar=AV["user"]):
        st.markdown(prompt)
    with st.chat_message("assistant", avatar=AV["assistant"]):
        try:
            reply = st.write_stream(chat.stream_reply(msgs[-20:], uid, cur))
        except Exception as e:  # bad key, quota or network error
            reply = f"Sorry, the assistant failed: {type(e).__name__}: {str(e)[:250]}"
            st.error(reply)
    msgs.append({"role": "assistant", "content": reply})

foot, clear = st.columns([5, 1.2], vertical_alignment="center")
foot.caption(f"Powered by Google Gemini · Model: {chat.MODEL}")
if msgs and clear.button("New chat", use_container_width=True):
    st.session_state["chat"] = []
    st.rerun()
