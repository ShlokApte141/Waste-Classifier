"""Small HTML helpers for the design."""
import base64
import html

import streamlit as st

import api

TIPS = {
    "Organic": ["Put it in the wet / compost bin.",
                "Remove stickers, rubber bands and plastic bags first.",
                "Keep meat, fish and dairy out of home compost heaps."],
    "Recyclable": ["Put it in the dry recycling bin.",
                   "Empty and rinse it. Food residue can spoil a whole batch.",
                   "Flatten boxes and bottles to save space."],
}
TRAITS = {
    "Organic": ["Was alive or grown recently", "Soft, wet or breaks down quickly",
                "Smells or rots when left out"],
    "Recyclable": ["Plastic, paper, card, metal or glass", "Dry, hard and keeps its shape",
                   "Does not rot"],
}


def pill(label: str) -> str:
    return f'<span class="pill {label.lower()}">{html.escape(label)}</span>'


def conf_pill(c: float | None) -> str:
    if c is None:
        return ""
    kind, text = ("high", "High confidence") if c >= 0.85 else ("mod", "Moderate / low")
    return f'<span class="pill {kind}">{text} · {c * 100:.0f}%</span>'


@st.cache_data(ttl=15, show_spinner=False)
def _health() -> dict | None:
    return api.health()


def status_pill() -> str:
    ok = bool((_health() or {}).get("model_loaded"))
    return (f'<span class="status {"ok" if ok else "off"}"><i></i>'
            f'{"System connected" if ok else "API offline"}</span>')


def title(text: str, sub: str = "") -> str:
    return (f'<div class="pagehead"><div><h1 class="title">{text}</h1>'
            f'<div class="sub">{sub}</div></div>{status_pill()}</div>')


ICONS = {
    "layers": '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/>'
              '<polyline points="2 12 12 17 22 12"/>',
    "leaf": '<path d="M11 20A7 7 0 0 1 4 13c0-5 4-9 16-9 0 12-4 16-9 16z"/>'
            '<path d="M4 20c2-5 5-8 9-10"/>',
    "recycle": '<polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/>'
               '<path d="M3.5 9a9 9 0 0 1 14.9-3.4L23 10M1 14l4.6 4.4A9 9 0 0 0 20.5 15"/>',
    "trend": '<polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/>'
             '<polyline points="17 6 23 6 23 12"/>',
}


def stat_card(label: str, value: str, icon: str, caption: str, chip: str, tone: str) -> str:
    svg = ('<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
           f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICONS[icon]}</svg>')
    return (f'<div class="kpi"><div class="kpi-top"><div><div class="kpi-l">{label}</div>'
            f'<div class="kpi-v">{value}</div></div><div class="kpi-i {tone}">{svg}</div></div>'
            f'<div class="kpi-f"><span>{caption}</span><span class="chip {tone}">{chip}</span>'
            "</div></div>")


def conf_bar(p: float, label: str = "") -> str:
    return (f'<div class="barrow"><span>{html.escape(label)}</span>'
            f'<span>{p * 100:.1f}%</span></div>'
            f'<div class="bar"><i class="{label.lower()}" style="width:{p * 100:.1f}%"></i></div>')


def data_url(b: bytes | None) -> str | None:
    return None if not b else "data:image/jpeg;base64," + base64.b64encode(b).decode()


def log_card(row) -> str:
    img = f'<img src="{data_url(row.thumb)}" alt="">' if row.thumb else '<div class="noimg"></div>'
    where = html.escape(row.location) or "No location"
    note = f'<div class="note">{html.escape(row.note)}</div>' if row.note else ""
    conf = conf_pill(row.confidence) if row.confidence == row.confidence else ""
    return (f'<div class="logcard">{img}<div><div class="pills">{pill(row.label)}{conf}</div>'
            f'<div class="where">{where}</div>{note}'
            f'<div class="when">{row.ts:%d %b %Y, %H:%M} UTC</div></div></div>')
