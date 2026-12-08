"""
MindMate 🌈 - a private, colourful wellbeing companion for students.

Run:  streamlit run app.py
All data stays on your own computer in mindmate.db (SQLite).
"""
import os
import html
import random
import sqlite3
import hashlib
import datetime as dt

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="MindMate", page_icon="🌈", layout="wide")

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mindmate.db")

# --------------------------------------------------------------------------
# Content
# --------------------------------------------------------------------------
MOODS = {5: "😄 Great", 4: "🙂 Good", 3: "😐 Okay", 2: "😔 Low", 1: "😢 Struggling"}

AFFIRMATIONS = [
    "One bad day, one bad result, or one bad semester does not define you.",
    "You are allowed to rest. Rest is part of the work.",
    "Small steps still move you forward.",
    "You have survived every hard day so far. That is a 100% record.",
    "It's okay to ask for help. Strong people do it all the time.",
    "Your worth is not your CGPA.",
    "Progress, not perfection.",
    "You don't have to figure out your whole future today.",
    "Being tired doesn't mean you are failing. It means you've been trying.",
    "Feelings are visitors. They arrive, stay a while, and leave.",
    "You are more than your marks, your backlogs and your mistakes.",
    "Today you only need to do the next small thing.",
]

JOKES = [
    "Why did the student eat his homework? The teacher said it was a piece of cake. 🍰",
    "I told my laptop I needed a break. It said: 'Sure, I'll go to sleep.' 💤",
    "Why don't programmers like nature? Too many bugs. 🐛",
    "My brain has too many tabs open and one of them is playing music. 🎵",
    "Exam hall logic: you remember everything the moment you walk out. 🚪",
    "Why was the math book sad? It had too many problems. ➕",
]

JOY_CHALLENGES = [
    "Drink a full glass of water 💧",
    "Text one friend a funny meme 😂",
    "Step outside for 5 minutes and look at the sky ☁️",
    "Play one song that always makes you smile 🎧",
    "Stretch your arms above your head for 30 seconds 🙆",
    "Write down 3 things you did right today ✅",
    "Tidy just one small corner of your desk 🧹",
    "Call someone who makes you laugh 📞",
]

CRISIS_WORDS = [
    "suicide", "kill myself", "end my life", "want to die", "wanna die",
    "self harm", "self-harm", "hurt myself", "no reason to live",
    "can't go on", "cant go on", "better off dead", "end it all",
]

TOPIC_REPLIES = [
    (("exam", "fail", "backlog", "marks", "result", "cgpa", "attendance", "supply"),
     "Academic pressure can feel like the whole world is resting on one result. "
     "A setback in marks is a setback in marks, not a verdict on you. "
     "What is one small thing you could do for the next paper or subject?"),
    (("lonely", "alone", "no friends", "nobody", "no one"),
     "Feeling alone is really heavy, and I'm glad you said it out loud. "
     "Is there even one person, a friend, cousin or senior, you could send a small 'hey, free to talk?' message to?"),
    (("parents", "family", "home", "pressure", "expectation"),
     "Carrying family expectations while dealing with your own feelings is exhausting. "
     "Your feelings are valid even if they are hard to explain at home. "
     "What do you wish they understood about you right now?"),
    (("breakup", "relationship", "love", "crush", "heartbroken", "cheated"),
     "Heartache is real pain, and it makes everything else feel harder. "
     "Be gentle with yourself today. What would you tell a close friend in your place?"),
    (("placement", "job", "career", "future", "interview"),
     "Worrying about the future is a sign you care, but the future is not decided today. "
     "Let's shrink it: what is one action for this week, not this decade?"),
    (("tired", "sleep", "exhausted", "burnout", "can't focus", "cant focus"),
     "That sounds like burnout. Your mind and body are asking for a pause. "
     "Could you give yourself a 20-minute proper break right now, no phone, just rest?"),
    (("angry", "frustrated", "irritated", "hate"),
     "Anger often sits on top of hurt or stress. It's okay to feel it. "
     "Try the Calm Tools breathing exercise, then tell me what's underneath."),
]
DEFAULT_REPLY = ("Thank you for trusting me with that. I'm here, and there's no judgement. "
                 "Can you tell me a bit more about what happened, or what you're feeling in your body right now?")

DEFAULT_CHECKLIST = ["ID card", "Phone charger", "Water bottle", "Lab record / observation",
                     "Today's classes checked", "Medicines / vitamins (if any)", "Ate something", "Texted home"]

SYSTEM_PROMPT = (
    "You are MindMate, a warm, non-judgemental companion for college students in India. "
    "Listen first, validate feelings, ask one gentle question at a time, keep replies under 120 words. "
    "You are not a therapist and never diagnose. If the student mentions suicide, self-harm or being in danger, "
    "respond with care, encourage them to contact Tele-MANAS (14416 / 1-800-891-4416), emergency 112, "
    "or a trusted person right now."
)

# --------------------------------------------------------------------------
# Database
# --------------------------------------------------------------------------
def run(sql, params=(), fetch=False):
    con = sqlite3.connect(DB_PATH)
    try:
        cur = con.execute(sql, params)
        rows = cur.fetchall() if fetch else None
        con.commit()
        return rows
    finally:
        con.close()


def init_db():
    run("CREATE TABLE IF NOT EXISTS moods(id INTEGER PRIMARY KEY, ts TEXT, mood INTEGER, note TEXT)")
    run("CREATE TABLE IF NOT EXISTS vents(id INTEGER PRIMARY KEY, ts TEXT, text TEXT)")
    run("CREATE TABLE IF NOT EXISTS gratitude(id INTEGER PRIMARY KEY, ts TEXT, text TEXT)")
    run("CREATE TABLE IF NOT EXISTS wins(id INTEGER PRIMARY KEY, ts TEXT, text TEXT)")
    run("CREATE TABLE IF NOT EXISTS reminders(id INTEGER PRIMARY KEY, title TEXT, due TEXT, done INTEGER DEFAULT 0, category TEXT)")
    run("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT)")


def get_setting(key, default=""):
    rows = run("SELECT value FROM settings WHERE key=?", (key,), fetch=True)
    return rows[0][0] if rows else default


def set_setting(key, value):
    run("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))


def now_s():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M")


def esc(s):
    return html.escape(str(s))


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def hash_pin(pin, salt):
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), salt.encode(), 100_000).hex()


def is_crisis(text):
    t = text.lower()
    return any(w in t for w in CRISIS_WORDS)


def crisis_box():
    st.error(
        "💜 I'm really glad you shared this. You deserve support right now.\n\n"
        "**Tele-MANAS (free, 24x7): 14416 or 1-800-891-4416**  \n"
        "**Emergency: 112**  \n"
        "If you are in immediate danger, please call now or go to someone near you. "
        "You don't have to go through this alone."
    )


def affirmation_of_the_day():
    return AFFIRMATIONS[dt.date.today().toordinal() % len(AFFIRMATIONS)]


def mood_streak():
    rows = run("SELECT DISTINCT substr(ts,1,10) FROM moods", fetch=True)
    days = {r[0] for r in rows}
    d = dt.date.today()
    if d.isoformat() not in days:
        d -= dt.timedelta(days=1)
    n = 0
    while d.isoformat() in days:
        n += 1
        d -= dt.timedelta(days=1)
    return n


def companion_reply(history):
    """Use Claude if ANTHROPIC_API_KEY is set, otherwise a gentle rule-based reply."""
    key = os.getenv("ANTHROPIC_API_KEY")
    if key:
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=key)
            r = client.messages.create(
                model=os.getenv("MINDMATE_MODEL", "claude-sonnet-5-5"),
                max_tokens=400, system=SYSTEM_PROMPT, messages=history)
            return r.content[0].text
        except Exception:
            pass
    last = history[-1]["content"].lower()
    for words, reply in TOPIC_REPLIES:
        if any(w in last for w in words):
            return reply
    return DEFAULT_REPLY


# --------------------------------------------------------------------------
# Styling
# --------------------------------------------------------------------------
CSS = """
<style>
.stApp {background: linear-gradient(135deg,#fdf2ff 0%,#e8f4ff 50%,#fff4e6 100%);}
section[data-testid="stSidebar"] {background: linear-gradient(180deg,#c9b6ff 0%,#ffc9e6 100%);}
section[data-testid="stSidebar"] * {color:#3b2a66 !important;}
.hero {background: linear-gradient(120deg,#8e7cf8,#f58cc6,#ffb86b); color:white; padding:1.6rem 2rem;
       border-radius:24px; box-shadow:0 10px 28px rgba(142,124,248,.35); margin-bottom:1.2rem;}
.hero h1 {color:white; margin:0 0 .3rem 0; font-size:2rem;}
.hero p {margin:0; font-size:1.1rem; opacity:.95;}
.card {background:white; border-radius:20px; padding:1.1rem 1.3rem; box-shadow:0 6px 18px rgba(120,90,200,.14); margin-bottom:1rem;}
.pill {display:inline-block; padding:.15rem .7rem; border-radius:999px; background:#efe9ff; color:#5b3fd1; font-size:.8rem; margin-right:.4rem;}
div.stButton > button {border-radius:14px; font-weight:600;}
div[data-testid="stMetric"] {background:white; border-radius:18px; padding:.8rem 1rem; box-shadow:0 4px 14px rgba(120,90,200,.12);}
</style>
"""

BREATHING_HTML = """
<div style="display:flex;flex-direction:column;align-items:center;font-family:sans-serif;">
  <div id="c" style="width:120px;height:120px;border-radius:50%;margin:50px 0 40px;
       background:radial-gradient(circle,#b8a6ff,#7f6bff);box-shadow:0 0 40px #b8a6ff;
       transition:transform 4s ease-in-out;"></div>
  <div id="t" style="font-size:26px;color:#5b3fd1;font-weight:700;">Get ready...</div>
  <div style="color:#777;margin-top:8px;">Breathe in 4s · Hold 4s · Out 6s</div>
</div>
<script>
const c=document.getElementById('c'), t=document.getElementById('t');
function cycle(){
  t.textContent='Breathe in 🌬️'; c.style.transition='transform 4s ease-in-out'; c.style.transform='scale(1.7)';
  setTimeout(()=>{t.textContent='Hold ✋';},4000);
  setTimeout(()=>{t.textContent='Breathe out 😮‍💨'; c.style.transition='transform 6s ease-in-out'; c.style.transform='scale(1)';},8000);
  setTimeout(cycle,14000);
}
setTimeout(cycle,1000);
</script>
"""

TIMER_HTML = """
<div style="font-family:sans-serif;text-align:center;padding:10px;">
  <div id="d" style="font-size:64px;font-weight:800;color:#e0679d;">25:00</div>
  <div style="margin:10px;">
    <input id="m" type="number" value="25" min="1" max="120" style="width:70px;padding:6px;border-radius:8px;border:1px solid #ccc;"> min
  </div>
  <button onclick="start()" style="padding:10px 22px;border:none;border-radius:12px;background:#7f6bff;color:white;font-weight:700;cursor:pointer;">Start</button>
  <button onclick="stop()" style="padding:10px 22px;border:none;border-radius:12px;background:#ffb86b;color:white;font-weight:700;cursor:pointer;">Reset</button>
  <div id="msg" style="margin-top:12px;color:#5b3fd1;font-weight:600;"></div>
</div>
<script>
let tm=null;
function fmt(s){return String(Math.floor(s/60)).padStart(2,'0')+':'+String(s%60).padStart(2,'0');}
function start(){
  stop(); let s=parseInt(document.getElementById('m').value||25)*60;
  document.getElementById('msg').textContent='Focus! One thing only. You got this 💪';
  document.getElementById('d').textContent=fmt(s);
  tm=setInterval(()=>{s--; document.getElementById('d').textContent=fmt(s);
    if(s<=0){clearInterval(tm); document.getElementById('msg').textContent='Done! Take a 5 minute break 🎉';}},1000);
}
function stop(){ if(tm) clearInterval(tm); document.getElementById('d').textContent=fmt(parseInt(document.getElementById('m').value||25)*60); document.getElementById('msg').textContent=''; }
</script>
"""

def show_html(code, height):
    """Render an HTML/JS widget (uses st.iframe on new Streamlit, falls back on older versions)."""
    code = code.strip()
    if hasattr(st, "iframe"):
        st.iframe(code, height=height)
    else:
        components.html(code, height=height)


# --------------------------------------------------------------------------
# Lock screen
# --------------------------------------------------------------------------
def check_lock():
    salt, stored = get_setting("pin_salt"), get_setting("pin_hash")
    if not stored or st.session_state.get("unlocked"):
        return
    st.markdown("<div class='hero'><h1>🔒 MindMate is locked</h1><p>Your space is private. Enter your PIN.</p></div>",
                unsafe_allow_html=True)
    pin = st.text_input("PIN", type="password")
    if st.button("Unlock", type="primary"):
        if hash_pin(pin, salt) == stored:
            st.session_state.unlocked = True
            st.rerun()
        else:
            st.error("Wrong PIN")
    st.stop()


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------
def page_home():
    name = get_setting("name", "friend")
    h = dt.datetime.now().hour
    greet = "Good morning" if h < 12 else "Good afternoon" if h < 17 else "Good evening"
    st.markdown(f"<div class='hero'><h1>{greet}, {esc(name)} 🌈</h1><p>{esc(affirmation_of_the_day())}</p></div>",
                unsafe_allow_html=True)

    st.subheader("How are you feeling right now?")
    mood = st.radio("Mood", [5, 4, 3, 2, 1], index=2, horizontal=True,
                    format_func=lambda m: MOODS[m], label_visibility="collapsed")
    note = st.text_input("Anything you want to add? (optional)")
    if st.button("Save check-in ✨", type="primary"):
        run("INSERT INTO moods(ts,mood,note) VALUES (?,?,?)", (now_s(), mood, note))
        st.toast("Check-in saved 💜")
        if is_crisis(note):
            crisis_box()
        elif mood <= 2:
            st.info("Thank you for being honest. 💜 Try the **Calm Tools** page, write it out in **Safe Vent**, "
                    "or open **Help Now** if you want to reach someone.")
        elif mood >= 4:
            st.success("Lovely! Add it to your Happy Jar in the Happy Corner 🌟")

    today = dt.date.today().isoformat()
    due_today = run("SELECT COUNT(*) FROM reminders WHERE done=0 AND substr(due,1,10)<=? AND due<>''", (today,), fetch=True)[0][0]
    wins = run("SELECT COUNT(*) FROM wins", fetch=True)[0][0]
    avg = run("SELECT AVG(mood) FROM moods WHERE ts>=?", ((dt.datetime.now() - dt.timedelta(days=7)).strftime("%Y-%m-%d"),), fetch=True)[0][0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("🔥 Check-in streak", f"{mood_streak()} days")
    c2.metric("📈 7-day mood", f"{avg:.1f} / 5" if avg else "-")
    c3.metric("⏰ Due / overdue", due_today)
    c4.metric("🏆 Small wins", wins)

    st.markdown("### 🧠 Quick capture - don't let it slip")
    with st.form("quick", clear_on_submit=True):
        q = st.text_input("Type anything you might forget", placeholder="Submit record on Monday...")
        if st.form_submit_button("Remember it") and q.strip():
            run("INSERT INTO reminders(title,due,done,category) VALUES (?,?,0,?)", (q.strip(), "", "Quick"))
            st.toast("Saved to Memory Helper ✅")


def page_vent():
    st.markdown("<div class='hero'><h1>💬 Safe Vent</h1><p>No judgement. No audience. Say anything.</p></div>",
                unsafe_allow_html=True)
    tab1, tab2, tab3 = st.tabs(["✍️ Write it out", "🤝 Talk it out", "🔐 My private notes"])

    with tab1:
        text = st.text_area("What's on your mind?", height=200,
                            placeholder="You can write the things you can't say to anyone...")
        c1, c2 = st.columns(2)
        if c1.button("💾 Save privately", type="primary"):
            if text.strip():
                run("INSERT INTO vents(ts,text) VALUES (?,?)", (now_s(), text.strip()))
                st.success("Saved. It's only on your device. 💜")
                if is_crisis(text):
                    crisis_box()
            else:
                st.warning("Write something first.")
        if c2.button("🔥 Let it go (don't save)"):
            if text.strip():
                st.snow()
                st.success("Released. You said it, and now it's out of your head. 🌬️")
                if is_crisis(text):
                    crisis_box()

    with tab2:
        st.caption("A gentle companion. Not a therapist. "
                   "Set ANTHROPIC_API_KEY to enable the smarter AI companion; otherwise it uses simple supportive replies.")
        st.session_state.setdefault("chat", [])
        for m in st.session_state.chat:
            with st.chat_message(m["role"], avatar="🧑‍🎓" if m["role"] == "user" else "🌈"):
                st.write(m["content"])
        msg = st.chat_input("Tell me what's going on...")
        if msg:
            st.session_state.chat.append({"role": "user", "content": msg})
            if is_crisis(msg):
                crisis_box()
            reply = companion_reply(st.session_state.chat)
            st.session_state.chat.append({"role": "assistant", "content": reply})
            st.rerun()
        if st.session_state.chat and st.button("Clear conversation"):
            st.session_state.chat = []
            st.rerun()

    with tab3:
        rows = run("SELECT id,ts,text FROM vents ORDER BY id DESC", fetch=True)
        if not rows:
            st.info("Nothing saved yet.")
        for vid, ts, t in rows:
            with st.expander(f"📝 {ts}"):
                st.write(t)
                if st.button("Delete this note", key=f"vd{vid}"):
                    run("DELETE FROM vents WHERE id=?", (vid,))
                    st.rerun()


def toggle_task(tid):
    run("UPDATE reminders SET done=? WHERE id=?", (1 if st.session_state[f"t{tid}"] else 0, tid))


def page_memory():
    st.markdown("<div class='hero'><h1>🧠 Memory Helper</h1><p>Your brain has enough to carry. Let me hold the small stuff.</p></div>",
                unsafe_allow_html=True)
    tab1, tab2, tab3, tab4 = st.tabs(["⏰ Reminders", "🌀 Brain dump", "🎒 Daily check", "🎯 Focus timer"])

    with tab1:
        with st.form("add_task", clear_on_submit=True):
            title = st.text_input("What should I remind you about?")
            c1, c2, c3, c4 = st.columns(4)
            cat = c1.selectbox("Type", ["Assignment", "Exam", "Lab record", "Fees / forms", "Personal", "Call home", "Health", "Other"])
            has_due = c2.checkbox("Has a deadline")
            d = c3.date_input("Date", value=dt.date.today())
            t = c4.time_input("Time", value=dt.time(18, 0))
            if st.form_submit_button("Add ➕") and title.strip():
                due = f"{d} {t:%H:%M}" if has_due else ""
                run("INSERT INTO reminders(title,due,done,category) VALUES (?,?,0,?)", (title.strip(), due, cat))
                st.rerun()

        rows = run("SELECT id,title,due,done,category FROM reminders ORDER BY done, due='' , due", fetch=True)
        now = now_s()
        groups = {"🚨 Overdue": [], "📅 Today": [], "🔜 Upcoming": [], "📝 No date": [], "✅ Done": []}
        for r in rows:
            _, _, due, done, _ = r
            if done:
                groups["✅ Done"].append(r)
            elif not due:
                groups["📝 No date"].append(r)
            elif due < now:
                groups["🚨 Overdue"].append(r)
            elif due[:10] == now[:10]:
                groups["📅 Today"].append(r)
            else:
                groups["🔜 Upcoming"].append(r)
        for label, items in groups.items():
            if not items:
                continue
            st.markdown(f"#### {label}")
            for tid, title, due, done, cat in items:
                c1, c2 = st.columns([8, 1])
                c1.checkbox(f"{title}  ·  {cat}" + (f"  ·  ⏰ {due}" if due else ""),
                            value=bool(done), key=f"t{tid}", on_change=toggle_task, args=(tid,))
                if c2.button("🗑️", key=f"del{tid}"):
                    run("DELETE FROM reminders WHERE id=?", (tid,))
                    st.rerun()
        if not rows:
            st.info("No reminders yet. Add your first one above 🎉")

    with tab2:
        st.caption("Dump everything in your head. One thing per line. I'll turn each line into a task.")
        dump = st.text_area("Brain dump", height=200, placeholder="Pay exam fee\nCall Amma\nSubmit lab record\nBuy pen refill")
        if st.button("Turn into tasks 🪄", type="primary"):
            lines = [l.strip() for l in dump.splitlines() if l.strip()]
            for l in lines:
                run("INSERT INTO reminders(title,due,done,category) VALUES (?,?,0,?)", (l, "", "Brain dump"))
            st.success(f"Added {len(lines)} tasks. Your head is lighter now 🌤️")

    with tab3:
        custom = [x for x in get_setting("checklist").split("\n") if x]
        items = DEFAULT_CHECKLIST + custom
        st.caption("Before you leave, did you remember...")
        checks = [st.checkbox(i, key=f"chk_{i}") for i in items]
        st.progress(sum(checks) / len(items))
        if all(checks):
            st.balloons()
            st.success("All set! Have a great day 🌟")
        new = st.text_input("Add your own item to this checklist")
        if st.button("Add item") and new.strip():
            set_setting("checklist", "\n".join(custom + [new.strip()]))
            st.rerun()

    with tab4:
        st.caption("25 minutes of focus, then a short break (Pomodoro).")
        show_html(TIMER_HTML, 260)


def entries_tab(table, prompt, empty_msg):
    with st.form(f"form_{table}", clear_on_submit=True):
        txt = st.text_input(prompt)
        if st.form_submit_button("Add 🌟") and txt.strip():
            run(f"INSERT INTO {table}(ts,text) VALUES (?,?)", (now_s(), txt.strip()))
            st.balloons()
    rows = run(f"SELECT ts,text FROM {table} ORDER BY id DESC LIMIT 15", fetch=True)
    if not rows:
        st.info(empty_msg)
    for ts, t in rows:
        st.markdown(f"<div class='card'><span class='pill'>{esc(ts)}</span> {esc(t)}</div>", unsafe_allow_html=True)


def page_happy():
    st.markdown("<div class='hero'><h1>🌈 Happy Corner</h1><p>Collect little good things. They add up.</p></div>",
                unsafe_allow_html=True)
    t1, t2, t3, t4 = st.tabs(["🙏 Gratitude", "🏆 Small wins", "🫙 Happy jar", "😄 Smile break"])
    with t1:
        entries_tab("gratitude", "One thing I'm grateful for today...", "Start with something tiny, like chai or a good song.")
    with t2:
        entries_tab("wins", "One thing I did right today...", "Even getting out of bed on a hard day counts.")
    with t3:
        st.caption("Pull out a random good memory when you need it.")
        if st.button("🫙 Open the jar", type="primary"):
            pool = run("SELECT text FROM gratitude UNION ALL SELECT text FROM wins", fetch=True)
            if pool:
                st.markdown(f"<div class='card' style='font-size:1.3rem'>✨ {esc(random.choice(pool)[0])}</div>",
                            unsafe_allow_html=True)
            else:
                st.info("Your jar is empty. Add gratitude or wins first and I'll keep them safe for you.")
    with t4:
        c1, c2 = st.columns(2)
        if c1.button("😂 Tell me a joke"):
            st.markdown(f"<div class='card'>{esc(random.choice(JOKES))}</div>", unsafe_allow_html=True)
        if c2.button("🎯 Tiny joy challenge"):
            st.markdown(f"<div class='card'>{esc(random.choice(JOY_CHALLENGES))}</div>", unsafe_allow_html=True)
        if st.button("🎉 Celebrate me!"):
            st.balloons()
            st.success(affirmation_of_the_day())


def page_calm():
    st.markdown("<div class='hero'><h1>🫧 Calm Tools</h1><p>When your mind is racing, start here.</p></div>",
                unsafe_allow_html=True)
    t1, t2, t3, t4 = st.tabs(["🌬️ Breathing", "🖐️ 5-4-3-2-1 grounding", "💪 Body relax", "🚑 Panic first-aid"])
    with t1:
        show_html(BREATHING_HTML, 380)
    with t2:
        st.caption("Look around you and name:")
        steps = ["5 things you can SEE 👀", "4 things you can TOUCH ✋", "3 things you can HEAR 👂",
                 "2 things you can SMELL 👃", "1 thing you can TASTE 👅"]
        done = [st.checkbox(s, key=f"g{i}") for i, s in enumerate(steps)]
        st.progress(sum(done) / 5)
        if all(done):
            st.success("Well done. Notice how your breathing feels now. 💜")
    with t3:
        st.markdown("""
Tense each area for **5 seconds**, then release for **10 seconds**:
1. Fists and forearms
2. Shoulders (up to your ears)
3. Face (scrunch, then relax)
4. Stomach
5. Legs and feet (point your toes)

Finish with three slow breaths.""")
    with t4:
        st.markdown("""
**If you feel a panic wave coming:**
- Tell yourself: *"This is panic. It feels awful but it will pass."*
- Sit down, feet flat on the floor, press them down.
- Breathe out slowly, longer than you breathe in.
- Splash cool water on your face or hold something cool.
- Do the 5-4-3-2-1 grounding exercise.
- Message someone: *"I'm having a rough moment, can you stay on call?"*""")


def page_insights():
    st.markdown("<div class='hero'><h1>📈 Mood Insights</h1><p>Patterns help you understand yourself.</p></div>",
                unsafe_allow_html=True)
    rows = run("SELECT ts,mood,note FROM moods ORDER BY ts", fetch=True)
    if not rows:
        st.info("Do a few check-ins on the Home page and your patterns will appear here.")
        return
    df = pd.DataFrame(rows, columns=["ts", "mood", "note"])
    df["ts"] = pd.to_datetime(df["ts"])
    st.subheader("Your mood over time")
    st.line_chart(df.set_index("ts")["mood"])

    now = pd.Timestamp.now()
    last7 = df[df.ts >= now - pd.Timedelta(days=7)]["mood"]
    prev7 = df[(df.ts < now - pd.Timedelta(days=7)) & (df.ts >= now - pd.Timedelta(days=14))]["mood"]
    c1, c2, c3 = st.columns(3)
    c1.metric("Average (all time)", f"{df['mood'].mean():.1f}")
    c2.metric("Last 7 days", f"{last7.mean():.1f}" if len(last7) else "-",
              f"{last7.mean() - prev7.mean():+.1f}" if len(last7) and len(prev7) else None)
    c3.metric("Check-ins", len(df))

    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    by_day = df.groupby(df.ts.dt.day_name())["mood"].mean().reindex(order).dropna()
    if len(by_day) > 1:
        st.subheader("Which days feel best?")
        st.bar_chart(by_day)
        st.caption(f"Toughest day so far: **{by_day.idxmin()}**. Plan something kind for yourself that day. 💜")

    st.download_button("⬇️ Download my mood data (CSV)", df.to_csv(index=False), "mood_history.csv", "text/csv")


def page_help():
    st.markdown("<div class='hero'><h1>🆘 Help Now</h1><p>Reaching out is a strength.</p></div>", unsafe_allow_html=True)
    st.error(
        "**If you are in danger or thinking about ending your life, please get help right now.**\n\n"
        "📞 **Tele-MANAS (India, free, 24x7): 14416 or 1-800-891-4416**\n\n"
        "🚨 **Emergency: 112**")
    st.caption("Numbers can change, so please verify them on the official Tele-MANAS / government website if a call doesn't connect.")

    name, phone = get_setting("trusted_name"), get_setting("trusted_phone")
    if name:
        st.success(f"💜 Your trusted person: **{name}** {('· ' + phone) if phone else ''}")
    else:
        st.info("Add a trusted person in Settings so they're one tap away here.")

    st.markdown("### 💌 Can't find the words? Copy one of these")
    scripts = [
        "Hey, I'm not doing great and I don't want to be alone with it. Can we talk?",
        "I'm struggling a bit and don't know how to explain it. Can you just stay with me for a while?",
        "I've been feeling really low lately. Could you check in on me this week?",
        "I need to talk to a counsellor. Can you come with me or help me find one?",
    ]
    for s in scripts:
        st.code(s, language=None)
    st.markdown("### 🎓 Other places to look\n- Your college counsellor or mentor\n- A trusted senior, friend or family member\n- A doctor or psychiatrist near you")


def page_settings():
    st.markdown("<div class='hero'><h1>⚙️ Settings</h1><p>Make MindMate yours.</p></div>", unsafe_allow_html=True)
    st.subheader("Profile")
    name = st.text_input("What should I call you?", value=get_setting("name"))
    tn = st.text_input("Trusted person's name", value=get_setting("trusted_name"))
    tp = st.text_input("Trusted person's phone", value=get_setting("trusted_phone"))
    if st.button("Save profile", type="primary"):
        set_setting("name", name)
        set_setting("trusted_name", tn)
        set_setting("trusted_phone", tp)
        st.success("Saved 💜")

    st.subheader("🔒 PIN lock")
    pin = st.text_input("New PIN (4+ digits)", type="password")
    c1, c2 = st.columns(2)
    if c1.button("Set / change PIN"):
        if len(pin) >= 4:
            salt = os.urandom(8).hex()
            set_setting("pin_salt", salt)
            set_setting("pin_hash", hash_pin(pin, salt))
            st.success("PIN set. Use 'Quick hide' in the sidebar to lock instantly.")
        else:
            st.warning("PIN must be at least 4 characters.")
    if c2.button("Remove PIN"):
        set_setting("pin_salt", "")
        set_setting("pin_hash", "")
        st.success("PIN removed.")

    st.subheader("🗑️ Delete everything")
    if st.checkbox("I understand this permanently deletes all my data") and st.button("Delete all data"):
        for tb in ["moods", "vents", "gratitude", "wins", "reminders", "settings"]:
            run(f"DELETE FROM {tb}")
        st.session_state.clear()
        st.rerun()


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
PAGES = {
    "🏠 Home": page_home,
    "💬 Safe Vent": page_vent,
    "🧠 Memory Helper": page_memory,
    "🌈 Happy Corner": page_happy,
    "🫧 Calm Tools": page_calm,
    "📈 Mood Insights": page_insights,
    "🆘 Help Now": page_help,
    "⚙️ Settings": page_settings,
}


def main():
    init_db()
    st.markdown(CSS, unsafe_allow_html=True)
    check_lock()
    st.sidebar.title("🌈 MindMate")
    choice = st.sidebar.radio("Menu", list(PAGES), label_visibility="collapsed")
    st.sidebar.markdown("---")
    if st.sidebar.button("🙈 Quick hide"):
        if get_setting("pin_hash"):
            st.session_state.unlocked = False
            st.rerun()
        else:
            st.sidebar.warning("Set a PIN in Settings first.")
    st.sidebar.caption("MindMate is a support tool, not a replacement for professional care.")
    PAGES[choice]()


main()
