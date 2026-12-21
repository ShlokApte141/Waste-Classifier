import pandas as pd
import streamlit as st

import store
import ui

user = st.session_state["user"]
uid = user["id"]
df = store.list_predictions(uid) if uid else pd.DataFrame()
total = len(df)
org = int((df.label == "Organic").sum()) if total else 0
rec = int((df.label == "Recyclable").sum()) if total else 0
avg = float(df.confidence.mean() * 100) if total else 0.0


def share(n: int) -> str:
    return f"{n / total * 100:.0f}% of scans" if total else "No scans yet"


st.markdown(ui.title("Dashboard", "FastAPI + TensorFlow CNN waste classifier"),
            unsafe_allow_html=True)

with st.container(key="hero"):
    st.markdown('<span class="chipw">WasteLens AI sorting engine</span>'
                '<h2>Welcome to WasteLens AI</h2>'
                '<p>Tell organic waste from recyclables in seconds. Upload a photo, get the bin, '
                'a confidence score and disposal tips from a CNN trained on 24,705 images '
                '(91% test accuracy).</p>', unsafe_allow_html=True)
    b1, b2, _ = st.columns([1.3, 1.1, 3])
    b1.page_link("views/classifier.py", label="Classify a photo", icon=":material/photo_camera:")
    b2.page_link("views/assistant.py", label="AI Assistant", icon=":material/smart_toy:")

k = st.columns(4)
k[0].markdown(ui.stat_card("Total scans", str(total), "layers",
                           "Saved to your account" if uid else "Guest: not saved",
                           f"{total} total", "green"), unsafe_allow_html=True)
k[1].markdown(ui.stat_card("Organic", str(org), "leaf", share(org), "Compost", "olive"),
              unsafe_allow_html=True)
k[2].markdown(ui.stat_card("Recyclable", str(rec), "recycle", share(rec), "Dry bin", "teal"),
              unsafe_allow_html=True)
k[3].markdown(ui.stat_card("Average confidence", f"{avg:.1f}<small>%</small>", "trend",
                           "Across saved scans", "High certainty" if avg >= 85 else "Mixed",
                           "green"), unsafe_allow_html=True)

c1, c2 = st.columns([1.5, 1], gap="medium")
with c1.container(border=True, key="distcard"):
    st.markdown('<div class="card-h">Class distribution</div>', unsafe_allow_html=True)
    if total:
        st.bar_chart(pd.DataFrame({"Organic": [org], "Recyclable": [rec]}), height=220,
                     color=["#4f7a28", "#1f6f8b"])
    else:
        st.markdown('<div class="empty">Classify a photo while signed in to see your '
                    'distribution.</div>', unsafe_allow_html=True)
with c2.container(border=True, key="modelcard"):
    st.markdown('<div class="card-h">Model status</div>', unsafe_allow_html=True)
    h = ui._health() or {}
    rows = [("API", "Connected" if h else "Offline"),
            ("Model", "Loaded" if h.get("model_loaded") else "Not loaded"),
            ("Classes", " / ".join(h.get("classes", [])) or "-"),
            ("Input size", "x".join(map(str, h.get("input_size", []))) or "-"),
            ("Test accuracy", "91%")]
    st.markdown("".join(f'<div class="mrow"><span>{a}</span><b>{b}</b></div>' for a, b in rows),
                unsafe_allow_html=True)
