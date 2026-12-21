import hashlib
import io
from pathlib import Path

import streamlit as st
from PIL import Image, ImageDraw

import api
import store
import ui

user = st.session_state["user"]
uid = user["id"]
SAMPLES = {"Banana peel": "banana", "PET bottle": "bottle", "Cardboard": "box",
           "Food wrapper": "wrapper"}


@st.cache_data
def sample_bytes(kind: str) -> bytes:
    for ext in ("jpg", "jpeg", "png"):  # real photos in frontend/samples/ win
        p = Path(__file__).resolve().parent.parent / "samples" / f"{kind}.{ext}"
        if p.exists():
            return p.read_bytes()
    im = Image.new("RGB", (320, 320), "#efece3")
    d = ImageDraw.Draw(im)
    if kind == "banana":
        d.pieslice((40, 20, 280, 300), 20, 160, fill="#f2c94c", outline="#8a6d1d", width=5)
        d.pieslice((70, 60, 250, 260), 20, 160, fill="#efece3")
        for x, y in ((120, 235), (170, 250), (215, 225)):
            d.ellipse((x, y, x + 14, y + 14), fill="#6b4f1d")
    elif kind == "bottle":
        d.rounded_rectangle((120, 60, 200, 290), 22, fill="#bfe3f5", outline="#3c7fa6", width=5)
        d.rectangle((140, 28, 180, 62), fill="#2f6fa0")
        d.rectangle((122, 150, 198, 210), fill="#ffffff")
    elif kind == "box":
        d.polygon([(50, 110), (160, 60), (270, 110), (160, 160)], fill="#d9a66b", outline="#8b5a2b")
        d.polygon([(50, 110), (160, 160), (160, 285), (50, 232)], fill="#c28a4e", outline="#8b5a2b")
        d.polygon([(270, 110), (160, 160), (160, 285), (270, 232)], fill="#b57a3f",
                  outline="#8b5a2b")
    else:
        d.polygon([(40, 90), (150, 40), (280, 80), (290, 200), (200, 290), (70, 260), (30, 170)],
                  fill="#f3e3a6", outline="#a98a2f")
        for x, y, r in ((110, 120, 26), (200, 170, 34), (120, 220, 20), (220, 100, 16)):
            d.ellipse((x - r, y - r, x + r, y + r), fill="#d9b84a")
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def demo_predict(data: bytes) -> dict:
    out = int(hashlib.sha1(data).hexdigest()[:6], 16) / 0xFFFFFF
    low, high = "Organic", "Recyclable"
    return {"label": high if out >= 0.5 else low, "confidence": round(max(out, 1 - out), 4),
            "probabilities": {low: round(1 - out, 4), high: round(out, 4)}, "inference_ms": 0.0}


def run(name: str, data: bytes, mime: str) -> None:
    with st.spinner("Checking the photo..."):
        res = api.predict(name, data, mime)
    demo = bool(res.get("unreachable"))
    if demo:
        res = demo_predict(data)
    st.session_state["ctx_off"] = False
    st.session_state["current"] = {"name": name, "data": data, "result": res, "demo": demo}
    if "error" not in res and not demo and uid:
        store.add_prediction(uid, name, res, data)
        st.toast("Saved to your History", icon="✅")


st.markdown(ui.title("Classifier", "Add a photo and find out which bin it belongs in."),
            unsafe_allow_html=True)
seen = st.session_state.setdefault("seen", set())
left, right = st.columns([1, 1.15], gap="medium")

with left.container(border=True, key="inputcard"):
    st.markdown('<div class="card-h">1 · Add a photo</div>', unsafe_allow_html=True)
    t_up, t_cam = st.tabs(["Upload", "Camera"])
    with t_up:
        f = st.file_uploader("Photo", type=["jpg", "jpeg", "png", "webp"],
                             label_visibility="collapsed")
    with t_cam:
        shot = st.camera_input("Camera", label_visibility="collapsed")
    inputs = ([(f.name, f.getvalue(), f.type)] if f else []) + (
        [("camera.jpg", shot.getvalue(), "image/jpeg")] if shot else [])
    for name, data, mime in inputs:
        h = hashlib.sha1(data).hexdigest()
        if h not in seen:
            seen.add(h)
            run(name, data, mime)
    st.markdown('<div class="card-h">Or try a specimen</div>', unsafe_allow_html=True)
    for col, (label, kind) in zip(st.columns(4), SAMPLES.items()):
        with col:
            st.image(sample_bytes(kind), use_container_width=True)
            if st.button(label, key=f"s_{kind}", use_container_width=True):
                run(f"{kind}.png", sample_bytes(kind), "image/png")
    st.caption("Simple drawings for quick tests. Real photos in frontend/samples/ replace them.")

cur = st.session_state.get("current")
ok = bool(cur) and "error" not in cur["result"]
with right.container(border=True, key="resultcard"):
    st.markdown('<div class="card-h">2 · Result</div>', unsafe_allow_html=True)
    if not cur:
        st.markdown('<div class="empty">Your result will appear here.</div>',
                    unsafe_allow_html=True)
    elif not ok:
        st.error(f"{cur['name']}: {cur['result']['error']}")
    else:
        res = cur["result"]
        lab, conf = res["label"], res["confidence"]
        c1, c2 = st.columns([1, 1.5])
        c1.image(cur["data"], use_container_width=True)
        c2.markdown(f'{ui.pill(lab)}{ui.conf_pill(conf)}<div class="label">{lab}</div>'
                    f'{ui.conf_bar(conf, "Confidence")}', unsafe_allow_html=True)
        if cur["demo"]:
            st.markdown('<div class="banner warn">Demo mode: the API is not reachable, so this '
                        'result is simulated and not saved.</div>', unsafe_allow_html=True)
        if conf < 0.75:
            st.markdown('<div class="banner warn">Low confidence. The model is not sure, so '
                        'check your local bin rules.</div>', unsafe_allow_html=True)
        st.markdown('<div class="card-h" style="margin-top:.8rem">Probabilities</div>' + "".join(
            ui.conf_bar(v, k) for k, v in res["probabilities"].items()), unsafe_allow_html=True)
        if st.button("Ask the AI Assistant about this", use_container_width=True):
            st.session_state["chat_seed"] = (f"Explain why {cur['name']} might be {lab.lower()} "
                                             "and how I should dispose of it.")
            st.switch_page("views/assistant.py")

if ok:
    def li(items: list[str]) -> str:
        return "<ul class='tl'>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"

    t1, t2 = st.columns(2, gap="medium")
    t1.markdown(f'<div class="card"><div class="card-h">How to dispose of it</div>'
                f'{li(ui.TIPS[lab])}</div>', unsafe_allow_html=True)
    t2.markdown(f'<div class="card"><div class="card-h">Key traits</div>'
                f'{li(ui.TRAITS[lab])}</div>', unsafe_allow_html=True)
    with st.container(border=True, key="savecard"):
        st.markdown('<div class="card-h">Save to your Sorting Logbook</div>',
                    unsafe_allow_html=True)
        with st.form("sighting", clear_on_submit=True, border=False):
            a, b = st.columns([1, 2])
            loc = a.text_input("Location", placeholder="Kitchen, park, school")
            note = b.text_input("Field note", placeholder="What was it? Anything unusual?")
            if st.form_submit_button("Save sighting", type="primary"):
                if uid is None:
                    st.warning("Create an account or use the demo account to save sightings.")
                else:
                    store.add_log(uid, lab, conf, loc, note, cur["data"])
                    st.toast("Sighting saved to your logbook", icon="📓")
