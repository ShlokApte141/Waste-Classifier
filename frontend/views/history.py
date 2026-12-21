import streamlit as st

import store
import ui

user = st.session_state["user"]
uid = user["id"]
st.markdown(ui.title("History", "Every photo you classified while signed in."),
            unsafe_allow_html=True)
if uid is None:
    st.markdown('<div class="banner info">Guests have no saved history. Sign out and create an '
                'account, or use the demo account.</div>', unsafe_allow_html=True)
    st.stop()

df = store.list_predictions(uid)
if df.empty:
    st.markdown('<div class="banner info">Nothing saved yet. Classify a photo and it will '
                'appear here.</div>', unsafe_allow_html=True)
else:
    a, b, c = st.columns([2, 2, 2])
    q = a.text_input("Search", placeholder="File name")
    cls = b.selectbox("Class", ["All", "Organic", "Recyclable"])
    conf = c.selectbox("Confidence", ["All", "High Confidence", "Moderate / Low"])
    view = df
    if q:
        view = view[view.filename.str.contains(q, case=False, na=False)]
    if cls != "All":
        view = view[view.label == cls]
    if conf == "High Confidence":
        view = view[view.confidence >= 0.85]
    elif conf == "Moderate / Low":
        view = view[view.confidence < 0.85]

    s = st.columns(3)
    for col, (num, txt) in zip(s, ((len(view), "Shown"),
                                    (int((view.label == "Organic").sum()), "Organic"),
                                    (int((view.label == "Recyclable").sum()), "Recyclable"))):
        col.markdown(f'<div class="stat"><b>{num}</b><span>{txt}</span></div>',
                     unsafe_allow_html=True)
    table = view.assign(photo=view.thumb.map(ui.data_url),
                        when=view.ts.dt.strftime("%Y-%m-%d %H:%M"))[
        ["id", "photo", "filename", "label", "confidence", "when"]]
    st.dataframe(table, hide_index=True, use_container_width=True, row_height=64, column_config={
        "id": "ID", "photo": st.column_config.ImageColumn("Photo", width="small"),
        "filename": "File", "label": "Class",
        "confidence": st.column_config.ProgressColumn("Confidence", min_value=0, max_value=1,
                                                      format="percent"),
        "when": "Time (UTC)"})

    d1, d2 = st.columns([3, 1], vertical_alignment="bottom")
    pick = d1.selectbox("Delete one record", view.id.tolist(), index=None,
                        placeholder="Choose a record",
                        format_func=lambda i: f"#{i}  {view.set_index('id').filename[i]}")
    if d2.button("Delete record", use_container_width=True) and pick is not None:
        store.delete_prediction(uid, int(pick))
        st.toast("Record deleted", icon="🗑️")
        st.rerun()
    with st.popover("Clear all history"):
        st.write("This deletes every prediction on your account.")
        if st.button("Yes, clear everything", type="primary"):
            store.clear_predictions(uid)
            st.rerun()

st.markdown('<div class="sec">Backup</div>', unsafe_allow_html=True)
e, i = st.columns(2, gap="large")
e.download_button("Export JSON backup", store.export_json(uid), "wastelens_backup.json",
                  "application/json", use_container_width=True)
up = i.file_uploader("Import a backup", type=["json"], label_visibility="collapsed")
if up and i.button("Import backup", use_container_width=True):
    try:
        n_p, n_l = store.import_json(uid, up.getvalue().decode("utf-8"))
        st.toast(f"Imported {n_p} predictions and {n_l} logbook entries", icon="✅")
        st.rerun()
    except ValueError as err:
        st.error(str(err))
