import streamlit as st

import store
import ui

user = st.session_state["user"]
uid = user["id"]
st.markdown(ui.title("Sorting Logbook", "Your own notes on what you sorted and where."),
            unsafe_allow_html=True)
if uid is None:
    st.markdown('<div class="banner info">The logbook needs an account. Sign out and create one, '
                'or use the demo account.</div>', unsafe_allow_html=True)
    st.stop()

with st.expander("Add an entry by hand"):
    with st.form("manual", clear_on_submit=True):
        lab = st.radio("Class", ["Organic", "Recyclable"], horizontal=True)
        loc = st.text_input("Location")
        note = st.text_area("Note")
        img = st.file_uploader("Photo (optional)", type=["jpg", "jpeg", "png", "webp"])
        if st.form_submit_button("Add entry", type="primary"):
            store.add_log(uid, lab, None, loc, note, img.getvalue() if img else None)
            st.toast("Entry added", icon="📓")
            st.rerun()

log = store.list_log(uid)
if log.empty:
    st.markdown('<div class="banner info">No entries yet. Save a sighting from the Classifier '
                'or add one above.</div>', unsafe_allow_html=True)
for row in log.itertuples():
    c1, c2 = st.columns([8, 1.2], vertical_alignment="center")
    c1.markdown(ui.log_card(row), unsafe_allow_html=True)
    if c2.button("Remove", key=f"rm{row.id}", use_container_width=True):
        store.delete_log(uid, int(row.id))
        st.toast("Entry removed", icon="🗑️")
        st.rerun()
