"""Interview Preparation — Instructions, Permissions, Avatar Check & POC Verification."""

import html

import streamlit as st
import streamlit.components.v1 as components

from ui import render_footer, render_kpi_card, render_navbar, render_page_header, status_badge_html
from utils import api_request, require_auth

st.set_page_config(
    page_title="Interview Preparation — InterVue AI",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

render_navbar(active_page="preparation")
require_auth()

interview_id = st.session_state.get("active_interview_id")
if not interview_id:
    render_page_header(
        title="Interview Preparation",
        subtitle="Check your device readiness, preview your tailored questions, and launch the 3D avatar.",
        badge="Pre-Flight Check",
    )
    with st.container(border=True):
        st.markdown(
            """<div style="text-align:center;padding:2rem 1rem;">
<span class="iv-badge iv-badge-amber">No active session</span>
<h3 style="margin:0.85rem 0 0.35rem 0;">Select or create an interview first</h3>
<p style="color:#94A3B8;font-size:0.93rem;max-width:480px;margin:0 auto;">
Start a new interview setup or open an existing session from your Dashboard.
</p>
</div>""",
            unsafe_allow_html=True,
        )
        c1, c2, c3, c4 = st.columns([1, 1.1, 1.1, 1])
        with c2:
            if st.button("Start New Interview", type="primary", icon=":material/add:", use_container_width=True):
                st.switch_page("pages/4_Interview_Setup.py")
        with c3:
            if st.button("Go to Dashboard", icon=":material/dashboard:", use_container_width=True):
                st.switch_page("pages/3_Dashboard.py")
    render_footer()
    st.stop()

ok, detail, _ = api_request("GET", f"/api/v1/interviews/{interview_id}", auth=True)
if not ok:
    st.error(detail)
    render_footer()
    st.stop()

session = detail["session"]
questions = detail.get("questions") or []

render_page_header(
    title=f"{session['job_title']}",
    subtitle=f"Candidate: {session['candidate_name']} · {len(questions)} personalized questions ready",
    badge="Interview Preparation",
)

st.markdown(status_badge_html(session["status"]), unsafe_allow_html=True)
st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

# Provider Readiness KPI Row
st_ok, status_data, _ = api_request("GET", "/api/v1/avatar/status")
if st_ok:
    bp_ready = bool(status_data.get("api_key_configured"))
    av_ready = bool(status_data.get("avatar_id_configured"))
    gq_model = status_data.get("groq_model") or "Missing"
    r1, r2, r3 = st.columns(3, gap="medium")
    with r1:
        render_kpi_card(
            "Beyond Presence Key",
            "Ready" if bp_ready else "Missing",
            "Live 3D avatar streaming" if bp_ready else "Add key to .env",
            "linear-gradient(90deg,#10B981,#34D399)" if bp_ready else "linear-gradient(90deg,#F59E0B,#FBBF24)",
        )
    with r2:
        render_kpi_card(
            "Avatar ID",
            "Ready" if av_ready else "Missing",
            "Configured for session" if av_ready else "Set BEYOND_PRESENCE_AVATAR_ID",
            "linear-gradient(90deg,#3B82F6,#60A5FA)" if av_ready else "linear-gradient(90deg,#F59E0B,#FBBF24)",
        )
    with r3:
        render_kpi_card(
            "Groq AI Model",
            str(gq_model) if len(str(gq_model)) <= 18 else str(gq_model)[:16] + "…",
            status_data.get("note", "Configured for follow-ups & report")[:48],
            "linear-gradient(90deg,#7C5CFF,#A78BFA)",
        )
else:
    st.error(status_data)

st.markdown("<div style='height:0.9rem;'></div>", unsafe_allow_html=True)

# Instructions Card
with st.container(border=True):
    st.markdown("#### Before You Start")
    tips = [
        ("01", "Use a quiet room and headphones for crisp audio and natural lip-sync playback."),
        ("02", "When the Beyond Presence avatar loads in the next step, allow microphone permission in your browser."),
        ("03", "Speak clearly at a normal pace and pause briefly after finishing each answer."),
        ("04", "You can end the interview at any time and still save your partial progress."),
        ("05", "Raw audio and video are not stored by InterVue AI by default."),
    ]
    for num, text in tips:
        st.markdown(
            f'<div style="display:flex;gap:0.75rem;align-items:center;margin:0.55rem 0;">'
            f'<span class="iv-badge iv-badge-purple" style="min-width:34px;justify-content:center;">{num}</span>'
            f'<span style="color:#CBD5E1;font-size:0.92rem;">{html.escape(text)}</span></div>',
            unsafe_allow_html=True,
        )

# Preview question plan
with st.expander(f"Preview Your {len(questions)} Personalized Questions"):
    for q in questions:
        cat = str(q.get("category", "")).replace("_", " ").title()
        diff = str(q.get("difficulty", "medium")).title()
        st.markdown(
            f'<div style="padding:0.55rem 0;border-bottom:1px solid rgba(148,163,184,0.09);">'
            f'<span class="iv-badge iv-badge-blue" style="margin-right:0.45rem;">Q{q["question_order"]}</span>'
            f'<span class="iv-badge iv-badge-slate" style="margin-right:0.45rem;">{html.escape(cat)}</span>'
            f'<span class="iv-badge iv-badge-purple" style="margin-right:0.55rem;">{html.escape(diff)}</span>'
            f'<span style="color:#E2E8F0;font-size:0.91rem;">{html.escape(str(q["question_text"]))}</span></div>',
            unsafe_allow_html=True,
        )

# Phase 5 POC Verification Panel
with st.expander("Phase 5 Verification: Test Beyond Presence Avatar & Lip Sync"):
    st.caption(
        "Use this helper to verify your Beyond Presence avatar in this browser before running a full interview: "
        "(1) avatar video loads, (2) voice output plays, (3) mouth movement matches speech, (4) microphone input works."
    )
    if st.button("Create Quick POC Avatar Test", icon=":material/videocam:"):
        with st.spinner("Creating Beyond Presence POC agent..."):
            p_ok, p_data, _ = api_request("POST", "/api/v1/avatar/poc-agent", json_body={}, auth=True)
        if not p_ok:
            st.error(p_data)
        else:
            st.session_state["poc_embed_url"] = p_data["embed_url"]
            st.success("POC agent created! Test voice and lip sync below.")
    if st.session_state.get("poc_embed_url"):
        components.html(
            f'<iframe src="{st.session_state["poc_embed_url"]}" width="100%" height="520" '
            'allow="camera; microphone; fullscreen" frameborder="0" style="border:1px solid rgba(124,92,255,0.35);border-radius:14px;background:#070B14;"></iframe>',
            height=540,
        )

st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

with st.container(border=True):
    mic_confirm = st.checkbox(
        "I have reviewed the instructions and I am ready to allow microphone permission when the avatar opens."
    )
    st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)
    col_prep, col_back = st.columns([2.2, 1], gap="small")
    with col_prep:
        if st.button(
            "Prepare Avatar & Enter Interview Room",
            type="primary",
            icon=":material/play_arrow:",
            disabled=not mic_confirm,
            use_container_width=True,
        ):
            with st.spinner("Initializing Beyond Presence 3D avatar session..."):
                prep_ok, prep_data, _ = api_request(
                    "POST",
                    f"/api/v1/interviews/{interview_id}/prepare",
                    json_body={},
                    auth=True,
                    timeout=60.0,
                )
            if not prep_ok:
                st.error(
                    f"Could not start avatar session: {prep_data}\n\n"
                    "The interview has NOT been started. Check your Beyond Presence credentials in .env and try again."
                )
            else:
                start_ok, start_err, _ = api_request(
                    "POST", f"/api/v1/interviews/{interview_id}/start", auth=True
                )
                if not start_ok:
                    st.error(start_err)
                else:
                    st.success("Beyond Presence avatar ready! Entering the interview room...")
                    st.switch_page("pages/6_Interview_Room.py")
    with col_back:
        if st.button("Back to Dashboard", icon=":material/arrow_back:", use_container_width=True):
            st.switch_page("pages/3_Dashboard.py")

render_footer()
