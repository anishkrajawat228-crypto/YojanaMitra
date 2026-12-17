import html
import traceback
import streamlit as st
import config
from agent import get_llm_with_tools, stream_agent
from tools import find_schemes

st.set_page_config(page_title="YojanaMitra", page_icon="🇮🇳", layout="centered")

STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa",
    "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala",
    "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland",
    "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
    "Uttar Pradesh", "Uttarakhand", "West Bengal",
    "Andaman and Nicobar Islands", "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu", "Delhi", "Jammu and Kashmir",
    "Ladakh", "Lakshadweep", "Puducherry",
]

QUICK_QUESTIONS = [
    ("🔍 Which schemes can I apply for?", "Which government schemes am I eligible for?"),
    ("📄 What documents will I need?", "What documents do I need to apply for the schemes I qualify for?"),
    ("💰 Which scheme gives the most benefit?", "Among the schemes I qualify for, which one gives the biggest benefit?"),
    ("📝 How do I apply, step by step?", "Explain step by step how to apply for the schemes I qualify for."),
]

# ---------- Styling ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Baloo+2:wght@500;700;800&family=Hind:wght@400;500;600&display=swap');

.stApp, .stApp p, .stApp li, .stApp label, input, textarea, button { font-family: 'Hind', sans-serif; }
h1, h2, h3, .ym-title { font-family: 'Baloo 2', sans-serif !important; }

#MainMenu, footer { visibility: hidden; }
.block-container { padding-top: 2rem; max-width: 900px; }

/* Hero */
.ym-hero { background: #1b2559; color: #fff; border-radius: 18px; padding: 2rem 2rem 1.6rem;
           position: relative; overflow: hidden; margin-bottom: 1.2rem; }
.ym-stripe { display: flex; position: absolute; left: 0; right: 0; top: 0; height: 7px; }
.ym-stripe span { flex: 1; }
.ym-hero .ym-deva { font-family: 'Baloo 2', sans-serif; font-weight: 800; font-size: 3.4rem; line-height: 1.15; margin: .8rem 0 0; color: #fff; }
.ym-hero .ym-latin { font-family: 'Baloo 2', sans-serif; font-weight: 500; font-size: 1.2rem; color: #FFB566; margin: 0; }
.ym-hero .ym-tag { font-size: 1.05rem; color: #dfe3f5; margin: .9rem 0 0; max-width: 34rem; line-height: 1.5; }

.ym-label { font-weight: 600; font-size: .95rem; margin-bottom: .3rem; opacity: .8; }

/* Quick question buttons */
.stButton > button { width: 100%; text-align: left; border-radius: 12px; padding: .85rem 1rem;
           border: 1px solid rgba(128,128,128,.35); font-weight: 500; transition: border-color .15s, background .15s; }
.stButton > button:hover { border-color: #FF9933; background: rgba(255,153,51,.10); }
.stButton > button:focus-visible { outline: 3px solid #FF9933; outline-offset: 2px; }

/* Scheme cards */
.ym-count { font-family: 'Baloo 2', sans-serif; font-size: 1.5rem; font-weight: 700; margin: .4rem 0 .6rem; }
.ym-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: .8rem; margin-bottom: 1.4rem; }
.ym-card { border: 1px solid rgba(128,128,128,.3); border-left: 6px solid #138808; border-radius: 6px 14px 14px 6px; padding: .9rem 1rem; }
.ym-card b { font-family: 'Baloo 2', sans-serif; font-size: 1.1rem; line-height: 1.3; display: block; }
.ym-card div { margin-top: .35rem; }
.ym-card small { display: block; margin-top: .5rem; opacity: .75; line-height: 1.45; }

/* Sidebar */
section[data-testid="stSidebar"] h2 { font-size: 1.4rem; }
.ym-note { font-size: .85rem; opacity: .7; margin-top: 1.4rem; }
</style>
""", unsafe_allow_html=True)

def inr(n: int) -> str:
    """Format a number the Indian way: 1,00,000"""
    s = str(int(n))
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts + [tail])

# ---------- Sidebar: profile ----------
with st.sidebar:
    st.header("Your details")
    st.caption("We use these to find schemes that fit you.")
    with st.expander("About you", expanded=True):
        state = st.selectbox("State / Union Territory", STATES, index=STATES.index("Madhya Pradesh"))
        age = st.slider("Age", 0, 100, 18)
        gender = st.radio("Gender", ["female", "male", "other"], horizontal=True,
                          format_func=str.capitalize)
        category = st.selectbox("Category", ["general", "obc", "sc", "st"],
                                format_func=lambda c: c.upper() if c != "general" else "General")
        disability = st.toggle("I have a disability")

    with st.expander("Education and work", expanded=True):
        occupation = st.selectbox("Occupation", ["student", "farmer", "worker", "unemployed", "other"],
                                  format_func=str.capitalize)
        passed12 = st.toggle("I have passed Class 12", value=True)
        board, class12 = None, None
        if passed12:
            board = st.selectbox("Class 12 board", ["MP Board", "CBSE / ICSE", "Other board"])
            class12 = st.number_input("Class 12 percentage", 33.0, 100.0, 70.0, step=0.5)

    with st.expander("Family and home", expanded=True):
        income = st.number_input("Annual family income (₹)", 0, 10_000_000, 100000, step=10000)
        st.caption(f"= ₹{inr(income)} per year")
        area = st.radio("Where do you live?", ["rural", "urban"], horizontal=True,
                        format_func=str.capitalize)
        bpl = st.toggle("My family has a BPL card")

    if st.button("🗑️ Clear chat"):
        st.session_state.messages = []
        st.rerun()
    st.markdown('<p class="ym-note">Information is for guidance only. Please verify on the official website before applying.</p>',
                unsafe_allow_html=True)

details = dict(state=state, age=age, gender=gender, category=category, occupation=occupation,
               income=income, board=board, class12=class12, area=area, bpl=bpl, disability=disability)
matches = find_schemes(details)

marks = f"Class 12 {class12}% ({board})" if passed12 else "Class 12 not passed"
profile = (f"Age {age}, annual income Rs {income}, gender {gender}, occupation {occupation}, "
           f"category {category}, state {state}, {area} area, {marks}, "
           f"BPL card: {'yes' if bpl else 'no'}, disability: {'yes' if disability else 'no'}.")
eligible_now = "\n".join(
    f"- {m['name']}: {m['benefit']} (Apply: {m['apply']}) {m.get('note', '')}"
    for m in matches) or "No matching schemes found."

SYSTEM_PROMPT = f"""You are YojanaMitra, a helpful assistant for Indian citizens.
User profile: {profile}
Schemes this person matches by our eligibility rules:
{eligible_now}
Rules:
- The matching schemes above are already computed from the sidebar details.
- Call search_scheme_documents only when you need details such as documents needed, benefits or how to apply.
- Be quick and concise: at most 8 short bullet points.
- Mention state-specific details for {state} when the documents have them.
- Answer only from tool results. If unsure, say so.
- Use simple language, short sentences and bullet points.
- End with: 'Please verify details on the official website.'"""

@st.cache_resource
def load_llm():
    return get_llm_with_tools()

# ---------- Hero ----------
st.markdown("""
<div class="ym-hero"><div class="ym-stripe"><span style="background:#FF9933"></span><span style="background:#fff"></span><span style="background:#138808"></span></div><div class="ym-deva">योजनामित्र</div><div class="ym-latin">YojanaMitra</div><div class="ym-tag">Tell us a little about yourself and we will find the government schemes you can apply for.</div></div>
""", unsafe_allow_html=True)

esc = html.escape
if matches:
    cards = "".join(
        f'<div class="ym-card"><b>{esc(m["name"])}</b><div>{esc(m["benefit"])}</div>'
        f'<small>Apply: {esc(m["apply"])}'
        + (f'<br>{esc(m["note"])}' if m.get("note") else "")
        + '</small></div>'
        for m in matches)
    word = "scheme" if len(matches) == 1 else "schemes"
    st.markdown(f'<div class="ym-count">{len(matches)} {word} may suit you</div>'
                f'<div class="ym-grid">{cards}</div>', unsafe_allow_html=True)
else:
    st.info("No schemes match these details yet. Check your details in the sidebar.")

# ---------- Chat ----------
if "messages" not in st.session_state:
    st.session_state.messages = []

pending = st.session_state.pop("pending", None)

for m in st.session_state.messages:
    with st.chat_message(m["role"], avatar="🧑" if m["role"] == "user" else "🇮🇳"):
        st.markdown(m["content"])

if not st.session_state.messages and not pending:
    st.markdown('<p class="ym-label">Start with a question</p>', unsafe_allow_html=True)
    cols = st.columns(2)
    for i, (label, question_text) in enumerate(QUICK_QUESTIONS):
        if cols[i % 2].button(label, key=f"q{i}"):
            st.session_state.pending = question_text
            st.rerun()

question = st.chat_input("Ask about any scheme, e.g. Which scholarships can I get?") or pending

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user", avatar="🧑"):
        st.markdown(question)
    with st.chat_message("assistant", avatar="🇮🇳"):
        waiting = st.empty()
        waiting.caption("⏳ Checking schemes for you...")
        if True:
            try:
                answer = st.write_stream(
                    stream_agent(load_llm(), SYSTEM_PROMPT, st.session_state.messages))
            except RuntimeError as e:
                answer = f"⚠️ Setup problem: {e}"
            except Exception as e:
                traceback.print_exc()   # full details in the terminal
                err = f"{type(e).__name__}: {e}"
                if "404" in err or "NOT_FOUND" in err:
                    hint = ("The AI model name is no longer available. Set a current one in your "
                            ".env file, for example GEMINI_MODEL=gemini-3.8-flash")
                elif "429" in err or "RESOURCE_EXHAUSTED" in err:
                    hint = "The free API limit was reached. Wait a minute and try again."
                elif "FileNotFoundError" in err or "No such file" in err:
                    hint = "The scheme database is missing. Run python ingest.py first."
                else:
                    hint = "Something went wrong. Check your internet connection and API key."
                answer = f"⚠️ {hint}\n\n`{err[:250]}`"
        waiting.empty()
        if answer.startswith("⚠️"):
            st.markdown(answer)
    st.session_state.messages.append({"role": "assistant", "content": answer})
