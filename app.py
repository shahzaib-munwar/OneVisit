import io, json, re, uuid
from datetime import date
from pathlib import Path

import streamlit as st
from cryptography.fernet import Fernet

from agent import explain, route, setting
from checks import find_issues, mask
from services import SERVICES

DATA = Path(__file__).parent / "data"
DATA.mkdir(exist_ok=True)

def cipher():
    key = DATA / "secret.key"
    if not key.exists():
        key.write_bytes(Fernet.generate_key())
    return Fernet(key.read_bytes())

def save(name, raw):
    folder = DATA / st.session_state.sid
    folder.mkdir(exist_ok=True)
    (folder / f"{name}.enc").write_bytes(cipher().encrypt(raw))

def save_visit(records, summary):
    save("record", json.dumps(records, default=str).encode())
    save("summary", summary.encode())

def read_text(file):
    """Optional OCR. Returns '' if Tesseract is not installed or the file is unreadable."""
    try:
        import pytesseract
        from PIL import Image
        return pytesseract.image_to_string(Image.open(io.BytesIO(file.getvalue())))
    except Exception:
        return ""

st.set_page_config(page_title="OneVisit", page_icon="📋", layout="wide")
ss = st.session_state
ss.setdefault("sid", uuid.uuid4().hex)
ss.setdefault("chat", [])
ss.setdefault("step", 0)
ss.setdefault("page", "Home")
# Keep answers when their widgets are not on screen.
for key in list(ss):
    if key.startswith("w|") or key == "service":
        ss[key] = ss[key]

st.markdown("""<style>
h1,h2,h3 {color:#0B4F35}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius:16px}
.stButton button,.stDownloadButton button {border-radius:999px;font-weight:600}
.brand {font-size:2rem;font-weight:800;color:#0B6B45;text-align:center}
.tag {text-align:center;margin-bottom:1rem}
.steps {display:flex;margin:1rem 0}
.step {flex:1;text-align:center;border-top:4px solid #CFE3D9;padding-top:.5rem;color:#5B6B64}
.step b {display:inline-block;width:2rem;line-height:2rem;border-radius:50%;background:#CFE3D9;color:#fff}
.done,.now {border-color:#0B6B45;color:#0B4F35}
.done b,.now b {background:#0B6B45}
.now {font-weight:700}
</style>""", unsafe_allow_html=True)

ai = bool(setting("GROQ_API_KEY"))

with st.sidebar:
    st.markdown('<div class="brand">OneVisit</div><div class="tag">Prepare today. Visit confidently tomorrow.</div>',
                unsafe_allow_html=True)
    UR = st.radio("Language / زبان", ["English", "اردو"], horizontal=True) == "اردو"
    nav = st.empty()

def t(en, ur):
    return ur if UR else en

# The assistant runs before the menu and picker so it can set them.
with st.sidebar:
    st.subheader(t("Assistant", "اسسٹنٹ"))
    if ai:
        st.caption(t("Messages go to Groq. Do not type personal details.",
                     "پیغامات Groq کو جاتے ہیں۔ ذاتی معلومات نہ لکھیں۔"))
        box = st.container(height=240)
        msg = st.chat_input(t("I lost my CNIC...", "اپنا کام لکھیں..."))
        if msg:
            ss.chat.append(("user", msg))
            try:
                service, yes, reply = route(msg)
                if service:
                    ss.service, ss.step, ss.page = service, 0, "Home"
                    for q in yes:
                        ss[f"w|{service}|{q}"] = True
            except Exception:
                reply = "The assistant is unavailable. Choose a service on the page."
            ss.chat.append(("assistant", reply))
        for role, text in ss.chat:
            box.chat_message(role).write(text)
    else:
        st.info("Add GROQ_API_KEY to enable the assistant.")
    st.caption(f"Reference ID (quote it to have your data deleted): {ss.sid}")

page = nav.radio("Menu", ["Home", "Services", "About", "Help"], key="page")

def open_service(n):
    ss.service, ss.step, ss.page = n, 0, "Home"

if page == "Services":
    st.title(t("Services", "خدمات"))
    for col, (n, s) in zip(st.columns(3) * len(SERVICES), SERVICES.items()):
        with col.container(border=True):
            st.subheader(f"{s.get('icon', '📄')} {n}")
            st.write(f"{len(s['docs'])} basic documents")
            st.button("Start", key="go" + n, on_click=open_service, args=(n,))
    st.stop()
if page == "About":
    st.title("About OneVisit")
    st.write("OneVisit helps you check paperwork before visiting a government office, "
             "so missing or mismatched documents do not cost you a second trip. "
             "It is a student project, not an official government service.")
    st.stop()
if page == "Help":
    st.title("Help")
    st.markdown("1. Pick a service or ask the assistant.\n2. Answer the questions.\n"
                "3. Tick the documents you have and add their details.\n4. Review problems and download your summary.")
    st.stop()

name = st.selectbox(t("What do you need?", "آپ کو کیا کام ہے؟"), list(SERVICES), key="service",
                    format_func=lambda n: f"{SERVICES[n].get('icon', '📄')} {n}",
                    on_change=lambda: ss.update(step=0))
svc = SERVICES[name]
st.title(f"{svc.get('icon', '📄')} {name}")
st.write(t("Get your documents ready in just a few steps.", "چند مراحل میں اپنے کاغذات تیار کریں۔"))
if not svc["checked"]:
    st.warning(t("These requirements are samples and not yet verified. Confirm with the office.",
                 "یہ شرائط نمونہ ہیں اور ابھی تصدیق شدہ نہیں۔ دفتر سے تصدیق کریں۔"))

labels = t(["Situation", "Checklist", "Details", "Result"], ["صورتحال", "فہرست", "تفصیل", "نتیجہ"])
step = ss.step
marks = "".join(
    f'<div class="step {"done" if i < step else "now" if i == step else ""}">'
    f'<b>{"✓" if i < step else i + 1}</b><br>{x}</div>' for i, x in enumerate(labels))
st.markdown(f'<div class="steps">{marks}</div>', unsafe_allow_html=True)

required = list(svc["docs"])
for question, extra in svc["questions"].items():
    if ss.get(f"w|{name}|{question}"):
        required += extra

def key_of(doc, field):
    return f"w|{name}|{doc}|{field}"

main = st.container(border=True)
if step == 0:
    with main:
        st.subheader(t("Tell us your situation", "اپنی صورتحال بتائیں"))
        for question in svc["questions"]:
            st.toggle(question, key=f"w|{name}|{question}")
elif step == 1:
    with main:
        left, right = st.columns([3, 2])
        with left:
            st.subheader(t("Your personalised checklist", "آپ کی فہرست"))
            for doc in required:
                st.checkbox(doc, key=key_of(doc, "have"))
        with right:
            st.subheader(t("Progress", "پیش رفت"))
            n_ready = sum(bool(ss.get(key_of(d, "have"))) for d in required)
            st.progress(n_ready / len(required), text=f"{n_ready} / {len(required)} documents ready")
            st.info("Tick each document you have with you.", icon="💡")
elif step == 2:
    with main:
        consent = st.checkbox(t("I agree that my files and details are stored on this demo's server. I will upload sample documents only.",
                                "میں متفق ہوں کہ میری فائلیں اور معلومات اس ڈیمو کے سرور پر محفوظ ہوں، اور میں صرف نمونہ دستاویزات اپ لوڈ کروں گا۔"),
                              key="w|consent")
        for doc in required if consent else []:
            with st.expander(doc, expanded=bool(ss.get(key_of(doc, "have")))):
                left, right = st.columns(2)
                with left:
                    up = st.file_uploader(t("Photo or PDF", "تصویر یا پی ڈی ایف"), ["jpg", "jpeg", "png", "pdf"],
                                          key=f"up|{name}|{doc}")
                    if up:
                        save(re.sub(r"\W+", "_", f"{name}_{doc}"), up.getvalue())
                        ss[key_of(doc, "have")] = True
                        if up.type.startswith("image"):
                            st.image(up, width=220)
                            found = re.findall(r"\d{5}-\d{7}-\d|\d{2}[./-]\d{2}[./-]\d{4}", read_text(up))
                            if found:
                                st.caption("Read from image (please check): " + ", ".join(mask(f) or f for f in found))
                    st.checkbox(t("I have this document", "یہ دستاویز میرے پاس ہے"), key=key_of(doc, "have"))
                with right:
                    st.text_input(t("Name as written", "نام جیسا لکھا ہے"), key=key_of(doc, "name"))
                    span = dict(min_value=date(1900, 1, 1), max_value=date(2100, 1, 1), value=None)
                    st.date_input(t("Date of birth, if shown", "تاریخ پیدائش"), key=key_of(doc, "dob"), **span)
                    st.date_input(t("Expiry date, if shown", "میعاد ختم ہونے کی تاریخ"), key=key_of(doc, "expiry"), **span)
                    st.text_input(t("CNIC number, if shown", "شناختی کارڈ نمبر"), key=key_of(doc, "cnic"))

records = {d: {"name": ss.get(key_of(d, "name"), ""), "dob": ss.get(key_of(d, "dob")),
               "expiry": ss.get(key_of(d, "expiry")), "cnic": mask(ss.get(key_of(d, "cnic"), ""))}
           for d in required if ss.get(key_of(d, "have"))}

if step == 3:
    with main:
        issues = find_issues(required, svc["expiry_needed"], records)
        a, b = st.columns(2)
        a.metric(t("Documents ready", "تیار کاغذات"), f"{len(records)}/{len(required)}")
        b.metric(t("Problems found", "مسائل"), len(issues))
        for i in issues:
            st.error(i)
        if not issues:
            st.success(t("No problems found in what you entered.", "درج کردہ معلومات میں کوئی مسئلہ نہیں ملا۔"))
        st.subheader(t("Your visit steps", "آپ کے مراحل"))
        for n, x in enumerate(svc["steps"], 1):
            st.write(f"{n}. {x}")
        summary = "\n".join(
            [f"ONEVISIT: {name}", f"Date: {date.today()}", "", "Documents to carry:"]
            + [f"[{'x' if d in records else ' '}] {d}" for d in required]
            + ["", "Problems:"] + (issues or ["None found"])
            + ["", "Steps:"] + [f"{n}. {x}" for n, x in enumerate(svc["steps"], 1)]
            + ["", f"Source: {svc['source']}", "Unofficial. Confirm requirements and fees with the office."])
        if ss.get("w|consent"):
            st.download_button(t("Download summary", "خلاصہ ڈاؤن لوڈ کریں"), summary, "visit_summary.txt",
                               type="primary", on_click=save_visit, args=(records, summary))
        else:
            st.download_button(t("Download summary", "خلاصہ ڈاؤن لوڈ کریں"), summary, "visit_summary.txt",
                               type="primary")
        if ai and issues and st.button(t("Explain how to fix (AI)", "حل سمجھائیں (AI)")):
            st.caption("Problem list is sent to Groq. AI answers can be wrong.")
            try:
                with st.spinner("..."):
                    st.write(explain(name, issues, UR))
            except Exception:
                st.error("The assistant is unavailable right now.")

back, _, forward = st.columns([1, 4, 1])
if step > 0:
    back.button(t("← Back", "واپس"), on_click=lambda: ss.update(step=step - 1), use_container_width=True)
if step < 3:
    forward.button(t("Next →", "اگلا"), type="primary", on_click=lambda: ss.update(step=step + 1),
                   use_container_width=True)

with st.container(border=True):
    st.subheader(t("Helpful information", "مفید معلومات"))
    a, b, c, d = st.columns(4)
    a.markdown("**Required documents**\n\n" + ", ".join(required))
    b.markdown("**Fees**\n\nNot verified yet. Confirm at the office.")
    c.markdown("**Office location**\n\nCheck the official source.")
    d.markdown("**Official source**\n\n" + svc["source"])
