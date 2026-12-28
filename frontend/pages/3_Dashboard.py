"""Candidate Dashboard & Interview History (FR-03, FR-14)."""

import html

import streamlit as st

from ui import (
    build_score_trend_chart,
    build_status_breakdown_chart,
    render_footer,
    render_kpi_card,
    render_navbar,
    status_badge_html,
)
from utils import api_request, require_auth

st.set_page_config(
    page_title="Dashboard — InterVue AI",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

render_navbar(active_page="dashboard")
user = require_auth()
display_name = str(user.get("display_name") or "Candidate")

# Header Row with Welcome Message + Primary Actions
h_left, h_right = st.columns([2.2, 1.15], vertical_alignment="center")
with h_left:
    st.markdown(
        f"""<div class="iv-page-header" style="margin-bottom:0.25rem;">
<span class="iv-badge iv-badge-purple">Candidate Dashboard</span>
<h1 class="iv-page-title">Welcome back, <span class="iv-gradient-text">{html.escape(display_name)}</span></h1>
<p class="iv-page-sub">Track your mock interview performance, resume active sessions, and review detailed reports.</p>
</div>""",
        unsafe_allow_html=True,
    )
with h_right:
    b1, b2 = st.columns([1.25, 1], gap="small")
    with b1:
        if st.button("Start New Interview", type="primary", icon=":material/add:", use_container_width=True):
            st.switch_page("pages/4_Interview_Setup.py")
    with b2:
        if st.button("Try Demo", icon=":material/visibility:", use_container_width=True):
            st.switch_page("pages/8_Demo.py")

st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

ok, interviews, _ = api_request("GET", "/api/v1/interviews", auth=True)
if not ok:
    st.error(interviews)
    render_footer()
    st.stop()

interviews = interviews or []

# Compute Dashboard Metrics
total_count = len(interviews)
completed_sessions = [i for i in interviews if str(i.get("status", "")).lower() == "completed"]
active_sessions = [
    i for i in interviews if str(i.get("status", "")).lower() in {"created", "preparing", "ready", "in_progress"}
]
reports_available = [i for i in interviews if i.get("has_report")]
scored_sessions = [
    i for i in interviews if i.get("has_report") and isinstance(i.get("overall_score"), (int, float))
]
avg_score = round(sum(float(i["overall_score"]) for i in scored_sessions) / len(scored_sessions), 1) if scored_sessions else None
best_item = max(scored_sessions, key=lambda x: float(x["overall_score"])) if scored_sessions else None

# KPI Cards Row
k1, k2, k3, k4 = st.columns(4, gap="medium")
with k1:
    render_kpi_card(
        label="Interviews Completed",
        value=str(len(completed_sessions)),
        subtitle=f"{total_count} total session{'s' if total_count != 1 else ''} · {len(active_sessions)} active",
        accent="linear-gradient(90deg,#7C5CFF,#A78BFA)",
    )
with k2:
    render_kpi_card(
        label="Average Score",
        value=f"{avg_score:.0f}/100" if avg_score is not None else "—",
        subtitle=f"Across {len(scored_sessions)} scored report{'s' if len(scored_sessions) != 1 else ''}" if scored_sessions else "Complete an interview to score",
        accent="linear-gradient(90deg,#3B82F6,#38BDF8)",
    )
with k3:
    render_kpi_card(
        label="Best Performance",
        value=f"{int(best_item['overall_score'])}/100" if best_item else "—",
        subtitle=f"{best_item.get('job_title', 'Role')[:26]} ({best_item.get('grade', 'N/A')})" if best_item else "No graded report yet",
        accent="linear-gradient(90deg,#10B981,#34D399)",
    )
with k4:
    render_kpi_card(
        label="Reports Ready",
        value=str(len(reports_available)),
        subtitle="Quick access below" if reports_available else "Generated after interview",
        accent="linear-gradient(90deg,#8B5CF6,#3B82F6)",
    )

st.markdown("<div style='height:1.4rem;'></div>", unsafe_allow_html=True)

# Empty state
if not interviews:
    with st.container(border=True):
        st.markdown(
            """<div style="text-align:center;padding:2.6rem 1.5rem;">
<span class="iv-badge iv-badge-blue">Ready to begin</span>
<h3 style="font-size:1.45rem;font-weight:700;margin:0.9rem 0 0.45rem 0;">No mock interviews yet</h3>
<p style="color:#94A3B8;font-size:0.95rem;max-width:520px;margin:0 auto 1.2rem auto;line-height:1.6;">
Upload your PDF or DOCX resume and a target job description to get 15–25 personalized
questions and practice with a live 3D AI interviewer avatar.
</p>
</div>""",
            unsafe_allow_html=True,
        )
        _, empty_cta, _ = st.columns([1.4, 1.2, 1.4])
        with empty_cta:
            if st.button("Start Your First Interview", type="primary", icon=":material/rocket_launch:", use_container_width=True):
                st.switch_page("pages/4_Interview_Setup.py")
    render_footer()
    st.stop()

# Analytics Charts Row
st.markdown("### Interview Performance")
chart_left, chart_right = st.columns([1.65, 1], gap="medium")

with chart_left:
    with st.container(border=True):
        st.markdown("**Score Trend**")
        st.caption("Your scored mock interviews over time")
        if scored_sessions:
            ordered = list(reversed(scored_sessions))
            trend_rows = []
            for idx, item in enumerate(ordered, start=1):
                date_str = (item.get("created_at") or "")[:10] or f"#{idx}"
                role_str = str(item.get("job_title") or "Role")
                short_role = role_str if len(role_str) <= 14 else role_str[:12] + "…"
                trend_rows.append(
                    {
                        "label": f"#{idx} {short_role}",
                        "role": role_str,
                        "date": date_str,
                        "score": float(item["overall_score"]),
                        "grade": str(item.get("grade") or "N/A"),
                    }
                )
            st.altair_chart(build_score_trend_chart(trend_rows), width="stretch", theme=None)
        else:
            st.markdown(
                """<div style="padding:3.2rem 1rem;text-align:center;color:#64748B;font-size:0.9rem;">
Complete and evaluate an interview session to unlock your score trend chart.
</div>""",
                unsafe_allow_html=True,
            )

with chart_right:
    with st.container(border=True):
        st.markdown("**Session Overview**")
        st.caption("Distribution by interview status")
        status_counts: dict[str, int] = {}
        for item in interviews:
            label = str(item.get("status", "created")).replace("_", " ").title()
            status_counts[label] = status_counts.get(label, 0) + 1
        st.altair_chart(build_status_breakdown_chart(status_counts), width="stretch", theme=None)

# Quick Access to Latest Report
if reports_available:
    latest_rep = reports_available[0]
    lr_id = latest_rep["id"]
    lr_role = html.escape(str(latest_rep.get("job_title", "Untitled Role")))
    lr_date = html.escape((latest_rep.get("created_at") or "")[:10] or "N/A")
    lr_score = latest_rep.get("overall_score")
    lr_grade = latest_rep.get("grade")
    score_badge = (
        f'<span class="iv-badge iv-badge-green">{lr_score}/100 ({html.escape(str(lr_grade))})</span>'
        if lr_score is not None
        else '<span class="iv-badge iv-badge-slate">Score unavailable</span>'
    )
    st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        qr_left, qr_right = st.columns([3.2, 1], vertical_alignment="center")
        with qr_left:
            st.markdown(
                f'<div style="display:flex;align-items:center;gap:0.75rem;flex-wrap:wrap;">'
                f'<span class="iv-badge iv-badge-purple">Latest Report</span>'
                f'<strong style="color:#F8FAFC;font-size:1rem;">{lr_role}</strong>'
                f'{score_badge}'
                f'<span style="color:#64748B;font-size:0.82rem;">{lr_date}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )
        with qr_right:
            if st.button("View Report", key=f"quick_rep_{lr_id}", type="primary", icon=":material/assessment:", use_container_width=True):
                st.session_state["selected_report_id"] = lr_id
                st.switch_page("pages/7_Interview_Report.py")

st.markdown("<div style='height:1.1rem;'></div>", unsafe_allow_html=True)

# Recent Interview History with Filter Pills
hist_l, hist_r = st.columns([1.8, 1.4], vertical_alignment="center")
with hist_l:
    st.markdown("### Recent Interview History")
with hist_r:
    selected_filter = st.segmented_control(
        "Filter",
        options=["All", "Completed", "Active", "Cancelled"],
        default="All",
        label_visibility="collapsed",
        key="dash_history_filter",
    )

def _matches_filter(item: dict) -> bool:
    st_val = str(item.get("status", "created")).lower()
    if selected_filter == "Completed":
        return st_val == "completed"
    if selected_filter == "Active":
        return st_val in {"created", "preparing", "ready", "in_progress", "failed"}
    if selected_filter == "Cancelled":
        return st_val == "cancelled"
    return True

filtered = [i for i in interviews if _matches_filter(i)]
if not filtered:
    st.info(f"No {str(selected_filter).lower()} interviews found.")
else:
    for item in filtered:
        interview_id = item["id"]
        role = str(item.get("job_title", "Untitled Role"))
        status = str(item.get("status", "created"))
        created = (item.get("created_at") or "")[:10]
        score = item.get("overall_score")
        grade = item.get("grade")
        candidate = str(item.get("candidate_name", ""))

        with st.container(border=True):
            c1, c2, c3, c4 = st.columns([3.1, 1.4, 1.5, 2.3], vertical_alignment="center")
            with c1:
                st.markdown(
                    f'<div style="font-weight:700;color:#F8FAFC;font-size:0.99rem;">{html.escape(role)}</div>'
                    f'<div style="color:#64748B;font-size:0.81rem;margin-top:0.15rem;">{html.escape(created or "N/A")} · {html.escape(candidate)}</div>',
                    unsafe_allow_html=True,
                )
            with c2:
                st.markdown(status_badge_html(status), unsafe_allow_html=True)
            with c3:
                if item.get("has_report") and score is not None:
                    st.markdown(
                        f'<span style="font-family:\'Plus Jakarta Sans\',sans-serif;font-weight:700;color:#F8FAFC;font-size:0.98rem;">{score}/100</span> '
                        f'<span class="iv-badge iv-badge-purple">{html.escape(str(grade or "N/A"))}</span>',
                        unsafe_allow_html=True,
                    )
                elif item.get("has_report"):
                    st.markdown('<span class="iv-badge iv-badge-slate">Unavailable</span>', unsafe_allow_html=True)
                else:
                    st.markdown('<span style="color:#64748B;font-size:0.83rem;">No report yet</span>', unsafe_allow_html=True)
            with c4:
                btn_cols = st.columns([1.05, 1, 0.72], gap="small")
                with btn_cols[0]:
                    if item.get("has_report"):
                        if st.button("Report", key=f"rep_{interview_id}", icon=":material/description:", use_container_width=True):
                            st.session_state["selected_report_id"] = interview_id
                            st.switch_page("pages/7_Interview_Report.py")
                with btn_cols[1]:
                    if status in {"created", "preparing", "ready", "in_progress", "failed"}:
                        if st.button("Open", key=f"open_{interview_id}", type="primary", icon=":material/arrow_forward:", use_container_width=True):
                            st.session_state["active_interview_id"] = interview_id
                            if status in {"ready", "in_progress"}:
                                st.switch_page("pages/6_Interview_Room.py")
                            else:
                                st.switch_page("pages/5_Interview_Preparation.py")
                with btn_cols[2]:
                    if st.button("", key=f"del_{interview_id}", icon=":material/delete:", help="Delete interview", use_container_width=True):
                        del_ok, del_res, _ = api_request(
                            "DELETE", f"/api/v1/interviews/{interview_id}", auth=True
                        )
                        if del_ok:
                            if st.session_state.get("active_interview_id") == interview_id:
                                st.session_state["active_interview_id"] = None
                            st.success("Interview deleted.")
                            st.rerun()
                        else:
                            st.error(del_res)

render_footer()
