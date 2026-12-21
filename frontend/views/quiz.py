import random

import streamlit as st

import ui

BANK = {
    "Organic": [("Banana peel", "Fruit peels rot into compost."),
                ("Apple core", "Fruit waste is soft and breaks down fast."),
                ("Eggshells", "Eggshells are natural and compost well."),
                ("Coffee grounds", "Grounds are plant matter that feeds compost."),
                ("Vegetable scraps", "Peelings and trimmings are classic compost."),
                ("Fallen leaves", "Leaves break down into soil."),
                ("Stale bread", "Bread is food waste and goes in the wet bin."),
                ("Grass clippings", "Garden waste is organic.")],
    "Recyclable": [("PET water bottle", "Clean plastic bottles are widely recycled."),
                   ("Cardboard box", "Flattened cardboard is a recycling staple."),
                   ("Aluminium can", "Metal cans can be recycled again and again."),
                   ("Glass jar", "Glass is recyclable when emptied and rinsed."),
                   ("Newspaper", "Paper goes back into pulp."),
                   ("Tin food can", "Steel cans are recyclable once rinsed."),
                   ("Office paper", "Clean paper is easy to recycle."),
                   ("Plastic detergent bottle", "Rigid plastic bottles are recycled.")],
}
CLUES = {"Organic": "It was alive recently, is soft or wet, and will rot into compost.",
         "Recyclable": "It is plastic, paper, card, metal or glass and can become something new."}

user = st.session_state["user"]
s = st.session_state.setdefault("quiz", {"score": 0, "total": 0, "streak": 0, "best": 0,
                                          "q": None, "answered": False, "n": 0, "last": None})


def new_question() -> None:
    cls = random.choice(list(BANK))
    other = "Recyclable" if cls == "Organic" else "Organic"
    correct = random.choice(BANK[cls])
    choices = [correct, *random.sample(BANK[other], 3)]
    random.shuffle(choices)
    s.update(q={"cls": cls, "correct": correct, "choices": [c[0] for c in choices]},
             answered=False, last=None, n=s["n"] + 1)


if s["q"] is None:
    new_question()
q = s["q"]

st.markdown(ui.title("Sorting Quiz", "Read the clue, then pick the item that belongs in the bin."),
            unsafe_allow_html=True)
a, b, c = st.columns(3)
for col, (num, txt) in zip((a, b, c), ((f"{s['score']} / {s['total']}", "Score"),
                                        (s["streak"], "Streak"), (s["best"], "Best streak"))):
    col.markdown(f'<div class="stat"><b>{num}</b><span>{txt}</span></div>', unsafe_allow_html=True)

st.markdown(f'<div class="sec">Which item goes in the {q["cls"]} bin?</div>'
            f'<div class="clue"><b>Clue:</b> {CLUES[q["cls"]]}</div>', unsafe_allow_html=True)
pick = st.radio("Choose one", q["choices"], index=None, key=f"pick{s['n']}",
                disabled=s["answered"], label_visibility="collapsed")

if not s["answered"]:
    if st.button("Check answer", type="primary"):
        if pick is None:
            st.warning("Pick one of the four items first.")
        else:
            ok = pick == q["correct"][0]
            s["total"] += 1
            s["score"] += ok
            s["streak"] = s["streak"] + 1 if ok else 0
            s["best"] = max(s["best"], s["streak"])
            s.update(answered=True, last=ok)
            st.rerun()
else:
    name, why = q["correct"]
    if s["last"]:
        st.success(f"Correct! {name}: {why}")
    else:
        st.error(f"Not quite. The answer was {name}. {why}")
    if st.button("Next question", type="primary"):
        new_question()
        st.rerun()
