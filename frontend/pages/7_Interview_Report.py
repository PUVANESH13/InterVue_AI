"""Interview Report Page (FR-13)."""

import streamlit as st

from ui import render_footer, render_navbar, render_page_header
from utils import api_request, render_report_view, require_auth

st.set_page_config(
    page_title="Interview Report — InterVue AI",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

render_navbar(active_page="report")
require_auth()

render_page_header(
    title="Interview Performance Report",
    subtitle="Evidence-based scores, category insights, transcript feedback, and coaching recommendations.",
    badge="Coaching Report",
)

report_interview_id = st.session_state.get("selected_report_id") or st.session_state.get("active_interview_id")
if not report_interview_id:
    with st.container(border=True):
        st.markdown(
            """<div style="text-align:center;padding:2rem 1rem;">
<span class="iv-badge iv-badge-blue">No report selected</span>
<h3 style="margin:0.85rem 0 0.35rem 0;">Choose an interview report from your Dashboard</h3>
<p style="color:#94A3B8;font-size:0.93rem;">Once an interview is completed and evaluated, its report appears here.</p>
</div>""",
            unsafe_allow_html=True,
        )
        _, bcol, _ = st.columns([1.4, 1.2, 1.4])
        with bcol:
            if st.button("Go to Dashboard", type="primary", icon=":material/dashboard:", use_container_width=True):
                st.switch_page("pages/3_Dashboard.py")
    render_footer()
    st.stop()

ok, report, _ = api_request("GET", f"/api/v1/interviews/{report_interview_id}/report", auth=True)
if not ok:
    st.error(report)
    if st.button("Back to Dashboard", icon=":material/arrow_back:"):
        st.switch_page("pages/3_Dashboard.py")
    render_footer()
    st.stop()

render_report_view(report)

st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)
col1, col2 = st.columns(2, gap="medium")
with col1:
    if st.button("Back to Dashboard", icon=":material/arrow_back:", use_container_width=True):
        st.switch_page("pages/3_Dashboard.py")
with col2:
    if st.button("Start Another Practice Interview", type="primary", icon=":material/add:", use_container_width=True):
        st.switch_page("pages/4_Interview_Setup.py")

render_footer()
