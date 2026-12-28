"""HR / Manager Isolated Demo Page (FR-15)."""

import html

import streamlit as st

from ui import render_footer, render_navbar, render_page_header, skill_pills_html
from utils import api_request, init_session_state, render_report_view

st.set_page_config(
    page_title="HR / Manager Demo — InterVue AI",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

init_session_state()
render_navbar(active_page="demo")

render_page_header(
    title="HR / Manager Product Demo",
    subtitle="Explore a complete mock interview workflow powered by synthetic data — zero real candidate exposure.",
    badge="Synthetic Demo Mode",
)

if st.session_state.get("demo_data") is None:
    with st.spinner("Loading isolated synthetic demo workspace..."):
        ok, data, _ = api_request("POST", "/api/v1/demo", timeout=10.0)
    if not ok:
        st.error(data)
        render_footer()
        st.stop()
    st.session_state["demo_data"] = data

demo = st.session_state["demo_data"]
candidate = demo["candidate"]
jd = demo["job_description"]
match = demo["match_summary"]

tab_overview, tab_questions, tab_report = st.tabs(
    ["Sample Candidate & JD", "Sample Interview Questions", "Sample Feedback Report"]
)

with tab_overview:
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        with st.container(border=True):
            st.markdown('<span class="iv-badge iv-badge-purple" style="margin-bottom:0.55rem;">Synthetic Candidate</span>', unsafe_allow_html=True)
            st.markdown(f"#### {html.escape(str(candidate['name']))}")
            st.markdown(
                f'<div style="color:#94A3B8;font-size:0.88rem;margin-bottom:0.75rem;">'
                f'<strong>Target Role:</strong> {html.escape(str(candidate["target_role"]))} · '
                f'<strong>Level:</strong> {html.escape(str(candidate["experience_level"]))}</div>',
                unsafe_allow_html=True,
            )
            st.write(candidate["resume_summary"])
    with c2:
        with st.container(border=True):
            st.markdown('<span class="iv-badge iv-badge-blue" style="margin-bottom:0.55rem;">Synthetic Job Description</span>', unsafe_allow_html=True)
            st.markdown(f"#### {html.escape(str(jd['title']))}")
            st.markdown("**Required Skills**")
            st.markdown(skill_pills_html(jd.get("required_skills"), "blue"), unsafe_allow_html=True)
            st.markdown("**Preferred Skills**")
            st.markdown(skill_pills_html(jd.get("preferred_skills"), "slate"), unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown("#### Preparation Match Summary")
        m1, m2 = st.columns(2, gap="medium")
        with m1:
            st.markdown("**Matching Skills**")
            st.markdown(skill_pills_html(match.get("matching_skills"), "green"), unsafe_allow_html=True)
        with m2:
            st.markdown("**Missing / Unclear Skills**")
            st.markdown(skill_pills_html(match.get("missing_or_unclear_skills"), "amber"), unsafe_allow_html=True)
        st.caption(match.get("preparation_notes", ""))

with tab_questions:
    st.markdown("### Sample Personalized Questions")
    for q in demo.get("sample_questions") or []:
        cat = str(q.get("category", "")).replace("_", " ").title()
        with st.container(border=True):
            st.markdown(
                f'<div style="display:flex;align-items:center;gap:0.5rem;margin-bottom:0.4rem;">'
                f'<span class="iv-badge iv-badge-purple">Q{q["question_order"]}</span>'
                f'<span class="iv-badge iv-badge-blue">{html.escape(cat)}</span></div>'
                f'<div style="color:#F1F5F9;font-size:0.96rem;line-height:1.55;">{html.escape(str(q["question_text"]))}</div>',
                unsafe_allow_html=True,
            )

with tab_report:
    render_report_view(demo["report"])

st.markdown("<div style='height:1.1rem;'></div>", unsafe_allow_html=True)
with st.container(border=True):
    cta_l, cta_r = st.columns([2.2, 1.3], vertical_alignment="center")
    with cta_l:
        st.markdown(
            """<h4 style="margin:0 0 0.25rem 0;">Ready to practise with your own resume?</h4>
<p style="color:#94A3B8;font-size:0.9rem;margin:0;">Create a private candidate account to upload a real PDF/DOCX resume and launch your 3D AI mock interview.</p>""",
            unsafe_allow_html=True,
        )
    with cta_r:
        b1, b2 = st.columns(2, gap="small")
        with b1:
            if st.button("Sign Up", type="primary", icon=":material/person_add:", use_container_width=True):
                st.switch_page("pages/2_Sign_Up.py")
        with b2:
            if st.button("Home", icon=":material/home:", use_container_width=True):
                st.switch_page("app.py")

render_footer()
