"""InterVue AI — Landing Page (FR-01)."""

import streamlit as st

from ui import render_footer, render_kpi_card, render_navbar
from utils import api_request, init_session_state, is_authenticated

st.set_page_config(
    page_title="InterVue AI — Mock Interview Practice",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

init_session_state()
render_navbar(active_page="home")

# Hero Section
st.markdown(
    """<div class="iv-hero">
<span class="iv-badge iv-badge-purple">AI-Powered Mock Interview Platform</span>
<h1 class="iv-hero-title">
Master Your Next Interview with an
<span class="iv-gradient-text">AI 3D Interviewer</span>
</h1>
<p class="iv-hero-sub">
Upload your resume and target job description, practise spoken answers with a lifelike
3D avatar, and receive structured, evidence-based coaching reports.
</p>
<p style="color:#64748B;font-size:0.82rem;margin:0 0 0.5rem 0;">
Strictly an interview-practice and coaching tool — never a hiring, screening, or rejection system.
</p>
</div>""",
    unsafe_allow_html=True,
)

# Centered CTA Row
_, cta_wrap, _ = st.columns([1.2, 3.6, 1.2])
with cta_wrap:
    c1, c2, c3 = st.columns(3, gap="small")
    with c1:
        if is_authenticated():
            if st.button("Go to Dashboard", type="primary", icon=":material/dashboard:", use_container_width=True):
                st.switch_page("pages/3_Dashboard.py")
        else:
            if st.button("Get Started Free", type="primary", icon=":material/arrow_forward:", use_container_width=True):
                st.switch_page("pages/2_Sign_Up.py")
    with c2:
        if st.button("Start Interview", icon=":material/play_circle:", use_container_width=True):
            if is_authenticated():
                st.switch_page("pages/4_Interview_Setup.py")
            else:
                st.switch_page("pages/1_Login.py")
    with c3:
        if st.button("Try Interactive Demo", icon=":material/visibility:", use_container_width=True):
            st.switch_page("pages/8_Demo.py")

st.markdown("<div style='height:2rem;'></div>", unsafe_allow_html=True)

# Highlight Strip
m1, m2, m3, m4 = st.columns(4, gap="medium")
with m1:
    render_kpi_card("Question Plan", "15–25", "Tailored to your resume & JD", "linear-gradient(90deg,#7C5CFF,#A78BFA)")
with m2:
    render_kpi_card("Live Interviewer", "3D Avatar", "Beyond Presence voice & lip sync", "linear-gradient(90deg,#3B82F6,#38BDF8)")
with m3:
    render_kpi_card("Scoring Rubric", "100 pts", "Evidence-based category breakdown", "linear-gradient(90deg,#10B981,#34D399)")
with m4:
    render_kpi_card("Data Privacy", "Private", "Supabase Auth & Row Level Security", "linear-gradient(90deg,#8B5CF6,#3B82F6)")

st.markdown("<div style='height:2.4rem;'></div>", unsafe_allow_html=True)

# How It Works
st.markdown(
    """<div style="text-align:center;margin-bottom:1.4rem;">
<span class="iv-badge iv-badge-blue">Simple 4-Step Workflow</span>
<h2 style="font-size:1.75rem;font-weight:800;margin:0.65rem 0 0.25rem 0;">How InterVue AI Works</h2>
<p style="color:#94A3B8;font-size:0.95rem;margin:0;">Go from resume upload to actionable feedback in minutes.</p>
</div>""",
    unsafe_allow_html=True,
)

steps = [
    ("01", "Upload & Match", "Upload your PDF or DOCX resume and paste a target job description for factual skill mapping."),
    ("02", "Personalized Plan", "Groq AI analyses your stated background and generates 15–25 tailored interview questions."),
    ("03", "Speak with Avatar", "Enter the studio room with a Beyond Presence 3D avatar featuring real-time voice and lip sync."),
    ("04", "Practical Report", "Review category scores, transcript evidence, improvement areas, and AI-labelled sample answers."),
]
scols = st.columns(4, gap="medium")
for col, (num, title, desc) in zip(scols, steps):
    with col:
        st.markdown(
            f"""<div class="iv-glass-card">
<span class="iv-step-num">STEP {num}</span>
<h4 style="font-size:1.05rem;font-weight:700;margin:0 0 0.45rem 0;">{title}</h4>
<p style="color:#94A3B8;font-size:0.88rem;line-height:1.58;margin:0;">{desc}</p>
</div>""",
            unsafe_allow_html=True,
        )

st.markdown("<div style='height:2.4rem;'></div>", unsafe_allow_html=True)

# Features & Privacy Side-by-Side
f_col, p_col = st.columns([1.15, 0.85], gap="large")
with f_col:
    st.markdown(
        """<div class="iv-glass-card">
<span class="iv-badge iv-badge-purple" style="margin-bottom:0.85rem;">Platform Capabilities</span>
<h3 style="font-size:1.32rem;font-weight:700;margin:0 0 1rem 0;">Built for realistic, fair practice</h3>
<div style="display:grid;gap:0.78rem;">
<div style="display:flex;gap:0.65rem;align-items:flex-start;">
<span style="color:#A78BFA;font-weight:700;">◆</span>
<span style="color:#CBD5E1;font-size:0.91rem;line-height:1.55;"><strong>Factual resume &amp; JD analysis</strong> — never fabricates or exaggerates missing experience.</span>
</div>
<div style="display:flex;gap:0.65rem;align-items:flex-start;">
<span style="color:#60A5FA;font-weight:700;">◆</span>
<span style="color:#CBD5E1;font-size:0.91rem;line-height:1.55;"><strong>Smart Groq follow-ups</strong> — probes deeper naturally when an answer is brief or incomplete.</span>
</div>
<div style="display:flex;gap:0.65rem;align-items:flex-start;">
<span style="color:#34D399;font-weight:700;">◆</span>
<span style="color:#CBD5E1;font-size:0.91rem;line-height:1.55;"><strong>Fresher-friendly evaluation</strong> — never penalizes accent, facial expressions, or limited job history.</span>
</div>
<div style="display:flex;gap:0.65rem;align-items:flex-start;">
<span style="color:#A78BFA;font-weight:700;">◆</span>
<span style="color:#CBD5E1;font-size:0.91rem;line-height:1.55;"><strong>Isolated HR / Manager demo</strong> — explore the full workflow with synthetic data and zero candidate exposure.</span>
</div>
</div>
</div>""",
        unsafe_allow_html=True,
    )
with p_col:
    st.markdown(
        """<div class="iv-glass-card">
<span class="iv-badge iv-badge-green" style="margin-bottom:0.85rem;">Privacy &amp; Consent</span>
<h3 style="font-size:1.32rem;font-weight:700;margin:0 0 1rem 0;">Your data stays yours</h3>
<div style="display:grid;gap:0.72rem;color:#94A3B8;font-size:0.89rem;line-height:1.55;">
<div>• Microphone permission is requested only inside the interview room when you start.</div>
<div>• Raw audio and video are <strong>not</strong> stored by InterVue AI by default.</div>
<div>• Resumes live in a private Supabase Storage bucket scoped strictly to your account.</div>
<div>• Resume text, transcripts, and API keys are never written to application logs.</div>
<div>• Delete any interview session and its records from your Dashboard at any time.</div>
</div>
</div>""",
        unsafe_allow_html=True,
    )

st.markdown("<div style='height:1.5rem;'></div>", unsafe_allow_html=True)

# Subtle live backend status check
with st.expander("System Status (No Secrets Shown)"):
    ok, data, _ = api_request("GET", "/health", timeout=5.0)
    if ok:
        services = data.get("services") or {}
        st.markdown(
            '<span class="iv-badge iv-badge-green" style="margin-bottom:0.75rem;">● FastAPI Backend Online</span>',
            unsafe_allow_html=True,
        )
        c1, c2, c3 = st.columns(3)
        sb_ok = bool(services.get("supabase_configured"))
        gq_ok = bool(services.get("groq_configured"))
        bp_ok = bool(services.get("beyond_presence_configured"))
        c1.markdown(
            f'**Supabase:** <span class="iv-badge {"iv-badge-green" if sb_ok else "iv-badge-amber"}">'
            f'{"Configured" if sb_ok else "Not configured"}</span>',
            unsafe_allow_html=True,
        )
        c2.markdown(
            f'**Groq AI:** <span class="iv-badge {"iv-badge-green" if gq_ok else "iv-badge-amber"}">'
            f'{"Configured" if gq_ok else "Not configured"}</span>',
            unsafe_allow_html=True,
        )
        c3.markdown(
            f'**Beyond Presence:** <span class="iv-badge {"iv-badge-green" if bp_ok else "iv-badge-amber"}">'
            f'{"Configured" if bp_ok else "Not configured"}</span>',
            unsafe_allow_html=True,
        )
    else:
        st.warning(data)

render_footer()
