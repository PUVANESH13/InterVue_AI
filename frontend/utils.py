"""Shared Streamlit helpers and FastAPI HTTP client.

Security rule: Streamlit NEVER reads SUPABASE_SERVICE_ROLE_KEY, GROQ_API_KEY,
or BEYOND_PRESENCE_API_KEY. It communicates strictly with the FastAPI backend
using the signed-in candidate's Supabase access token.
"""

import html
import os
from typing import Any

import httpx
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")


def init_session_state() -> None:
    defaults = {
        "is_authenticated": False,
        "access_token": None,
        "refresh_token": None,
        "user": None,
        "active_interview_id": None,
        "latest_resume": None,
        "latest_analysis": None,
        "setup_candidate_name": "",
        "setup_job_title": "",
        "selected_report_id": None,
        "demo_data": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def is_authenticated() -> bool:
    init_session_state()
    user = st.session_state.get("user")
    token = st.session_state.get("access_token")
    has_session = bool(
        isinstance(token, str)
        and token.strip()
        and isinstance(user, dict)
        and user.get("id")
    )
    if st.session_state.get("is_authenticated") != has_session:
        st.session_state["is_authenticated"] = has_session
    return has_session


def set_auth_session(user: dict[str, Any], access_token: str, refresh_token: str | None = None) -> bool:
    token = access_token.strip() if isinstance(access_token, str) else ""
    if not token or not isinstance(user, dict) or not user.get("id"):
        clear_auth_session()
        return False

    st.session_state["user"] = {
        "id": str(user["id"]),
        "email": str(user.get("email") or "").strip().lower(),
        "display_name": str(user.get("display_name") or "Candidate").strip() or "Candidate",
    }
    st.session_state["access_token"] = token
    st.session_state["refresh_token"] = (
        refresh_token.strip() if isinstance(refresh_token, str) and refresh_token.strip() else None
    )
    st.session_state["is_authenticated"] = True
    return True


def clear_auth_session() -> None:
    st.session_state["is_authenticated"] = False
    for key in (
        "access_token",
        "refresh_token",
        "user",
        "active_interview_id",
        "latest_resume",
        "latest_analysis",
        "selected_report_id",
    ):
        st.session_state[key] = None


def api_request(
    method: str,
    path: str,
    *,
    json_body: dict[str, Any] | None = None,
    files: dict[str, Any] | None = None,
    auth: bool = False,
    timeout: float = 60.0,
) -> tuple[bool, Any, int]:
    """Send an HTTP request to FastAPI. Returns (ok, data_or_error_message, status_code)."""
    url = f"{BACKEND_URL}{path}"
    headers: dict[str, str] = {}
    if auth:
        token = st.session_state.get("access_token")
        if not token:
            return False, "Please log in to continue.", 401
        headers["Authorization"] = f"Bearer {token}"

    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.request(method, url, headers=headers, json=json_body, files=files)
    except httpx.HTTPError:
        return (
            False,
            f"Could not connect to the FastAPI backend at {BACKEND_URL}. "
            "Make sure the backend server is running.",
            503,
        )

    if response.status_code == 401 and auth:
        clear_auth_session()
        return False, "Your session has expired. Please sign in again.", 401

    if response.status_code >= 400:
        try:
            raw_detail = response.json().get("detail")
            if isinstance(raw_detail, list) and raw_detail:
                first_msg = str(raw_detail[0].get("msg") or f"Request failed ({response.status_code}).")
                detail = first_msg.removeprefix("Value error, ").strip()
            elif raw_detail:
                detail = str(raw_detail)
            else:
                detail = f"Request failed ({response.status_code})."
        except ValueError:
            detail = f"Request failed ({response.status_code})."
        return False, detail, response.status_code

    if response.status_code == 204 or not response.content:
        return True, {}, response.status_code
    return True, response.json(), response.status_code


def require_auth() -> dict[str, Any]:
    """Protect a Streamlit page and return the current user dict."""
    init_session_state()
    if not is_authenticated():
        _, center, _ = st.columns([1, 2, 1])
        with center:
            with st.container(border=True):
                st.markdown(
                    """<div style="text-align:center;padding:0.75rem 0.5rem 0.5rem 0.5rem;">
<span class="iv-badge iv-badge-purple">Authentication Required</span>
<h3 style="margin:0.85rem 0 0.35rem 0;font-size:1.35rem;">Sign in to continue</h3>
<p style="color:#94A3B8;font-size:0.9rem;margin:0 0 1rem 0;">
This workspace is private to your candidate account and protected by Supabase Auth.
</p>
</div>""",
                    unsafe_allow_html=True,
                )
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("Log In", type="primary", icon=":material/login:", use_container_width=True, key="req_auth_login"):
                        st.switch_page("pages/1_Login.py")
                with col2:
                    if st.button("Create Account", icon=":material/person_add:", use_container_width=True, key="req_auth_signup"):
                        st.switch_page("pages/2_Sign_Up.py")
        st.stop()
    return st.session_state["user"]


def render_sidebar_account(active_page: str = "home") -> None:
    """Backward-compatible alias that now renders the horizontal top navigation bar."""
    from ui import render_navbar

    render_navbar(active_page=active_page)


def render_report_view(report: dict[str, Any]) -> None:
    """Reusable SaaS renderer for both candidate reports and isolated demo reports."""
    from ui import build_category_bar_chart, status_badge_html

    if report.get("is_demo"):
        st.markdown(
            '<div style="margin-bottom:1rem;">'
            '<span class="iv-badge iv-badge-amber">SYNTHETIC DEMO REPORT — Sample data only · No real candidate records</span>'
            '</div>',
            unsafe_allow_html=True,
        )

    job_title = html.escape(str(report.get("job_title", "Role")))
    candidate_name = html.escape(str(report.get("candidate_name", "Candidate")))
    interview_date = html.escape(str(report.get("interview_date") or "Not recorded"))
    status_html = status_badge_html(str(report.get("status", "completed")))
    score_available = bool(report.get("score_available") and report.get("overall_score") is not None)
    score_text = f"{report['overall_score']}" if score_available else "—"
    grade_text = str(report.get("grade", "N/A")) if score_available else "N/A"
    disclaimer = html.escape(str(report.get("disclaimer", "For interview practice only.")))

    # Executive Report Hero Banner
    st.markdown(
        f"""<div class="iv-score-hero">
<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:1.25rem;">
<div>
<div style="display:flex;align-items:center;gap:0.65rem;flex-wrap:wrap;margin-bottom:0.55rem;">
{status_html}
<span style="color:#94A3B8;font-size:0.82rem;">{interview_date}</span>
</div>
<h2 style="margin:0 0 0.25rem 0;font-size:1.65rem;font-weight:800;">{job_title}</h2>
<div style="color:#CBD5E1;font-size:0.92rem;">Candidate: <strong>{candidate_name}</strong></div>
<div style="color:#94A3B8;font-size:0.8rem;margin-top:0.55rem;">{disclaimer}</div>
</div>
<div style="display:flex;align-items:center;gap:1.25rem;">
<div style="text-align:center;background:rgba(8,12,23,0.55);border:1px solid rgba(148,163,184,0.18);border-radius:14px;padding:0.9rem 1.35rem;min-width:128px;">
<div style="color:#94A3B8;font-size:0.72rem;font-weight:600;text-transform:uppercase;letter-spacing:0.06em;">Overall Score</div>
<div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:2.1rem;font-weight:800;line-height:1.1;margin-top:0.2rem;background:linear-gradient(125deg,#A78BFA,#60A5FA);-webkit-background-clip:text;-webkit-text-fill-color:transparent;">{html.escape(score_text)}<span style="font-size:0.95rem;-webkit-text-fill-color:#64748B;">/100</span></div>
</div>
<div style="text-align:center;background:rgba(8,12,23,0.55);border:1px solid rgba(124,92,255,0.34);border-radius:14px;padding:0.9rem 1.15rem;min-width:92px;">
<div style="color:#94A3B8;font-size:0.72rem;font-weight:600;text-transform:uppercase;letter-spacing:0.06em;">Grade</div>
<div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:2.1rem;font-weight:800;line-height:1.1;margin-top:0.2rem;color:#F8FAFC;">{html.escape(grade_text)}</div>
</div>
</div>
</div>
</div>""",
        unsafe_allow_html=True,
    )

    # Category Breakdown: Chart + Detailed Bars
    category_scores = report.get("category_scores") or {}
    if category_scores:
        st.markdown("### Category Breakdown")
        chart_col, detail_col = st.columns([1.1, 1], gap="medium")
        with chart_col:
            with st.container(border=True):
                st.caption("Score distribution across evaluation dimensions")
                chart = build_category_bar_chart(category_scores)
                if chart is not None:
                    st.altair_chart(chart, width="stretch", theme=None)
                else:
                    st.info("No numeric category scores available for charting yet.")
        with detail_col:
            with st.container(border=True):
                for key, entry in category_scores.items():
                    label = key.replace("_", " ").title()
                    if isinstance(entry, dict):
                        score = entry.get("score")
                        weight = entry.get("weight")
                        notes = entry.get("notes", "")
                        weight_txt = f" · {int(weight * 100)}%" if isinstance(weight, (int, float)) else ""
                        if isinstance(score, (int, float)):
                            st.markdown(
                                f'<div style="display:flex;justify-content:space-between;align-items:baseline;margin-top:0.45rem;">'
                                f'<span style="font-weight:600;color:#E2E8F0;font-size:0.9rem;">{html.escape(label)}'
                                f'<span style="color:#64748B;font-weight:500;">{weight_txt}</span></span>'
                                f'<span style="font-weight:700;color:#A78BFA;font-size:0.88rem;">{int(score)}/100</span></div>',
                                unsafe_allow_html=True,
                            )
                            st.progress(min(max(int(score), 0), 100))
                        else:
                            st.markdown(f"**{label}{weight_txt}:** Score unavailable")
                        if notes:
                            st.caption(notes)

    # Resume / JD alignment
    rj = report.get("resume_jd_summary") or {}
    if rj:
        st.markdown("### Resume & Job Description Summary")
        with st.container(border=True):
            if rj.get("summary"):
                st.write(rj["summary"])
            if rj.get("technical_and_project_knowledge"):
                st.markdown(f"**Technical & Project Knowledge:** {rj['technical_and_project_knowledge']}")
            if "answered_questions" in rj and "total_questions" in rj:
                st.markdown(
                    f'<span class="iv-badge iv-badge-blue">Transcripts captured: {rj["answered_questions"]} / {rj["total_questions"]} questions</span>',
                    unsafe_allow_html=True,
                )

    col_s, col_i = st.columns(2, gap="medium")
    with col_s:
        with st.container(border=True):
            st.markdown("#### Key Strengths")
            strengths = report.get("strengths") or []
            if strengths:
                for item in strengths:
                    st.markdown(
                        f'<div style="display:flex;gap:0.55rem;align-items:flex-start;margin:0.45rem 0;">'
                        f'<span style="color:#34D399;font-weight:700;">✓</span>'
                        f'<span style="color:#CBD5E1;font-size:0.91rem;line-height:1.5;">{html.escape(str(item))}</span></div>',
                        unsafe_allow_html=True,
                    )
            else:
                st.caption("No strengths recorded yet.")
    with col_i:
        with st.container(border=True):
            st.markdown("#### Improvement Areas")
            improvements = report.get("improvements") or []
            if improvements:
                for item in improvements:
                    st.markdown(
                        f'<div style="display:flex;gap:0.55rem;align-items:flex-start;margin:0.45rem 0;">'
                        f'<span style="color:#FBBF24;font-weight:700;">→</span>'
                        f'<span style="color:#CBD5E1;font-size:0.91rem;line-height:1.5;">{html.escape(str(item))}</span></div>',
                        unsafe_allow_html=True,
                    )
            else:
                st.caption("No improvement areas listed.")

    # Question-wise feedback
    qf = report.get("question_feedback") or []
    if qf:
        st.markdown("### Question-wise Feedback")
        for item in qf:
            q_order = item.get("question_order", "?")
            q_score = item.get("score")
            score_label = f"{q_score}/100" if isinstance(q_score, (int, float)) else "No score"
            with st.expander(f"Q{q_order}: {item.get('question_text', 'Question')}  ·  {score_label}"):
                transcript = item.get("candidate_transcript") or ""
                if transcript:
                    st.markdown("**Your Transcript**")
                    st.markdown(
                        f'<div style="background:rgba(8,12,23,0.7);border:1px solid rgba(148,163,184,0.14);border-radius:10px;padding:0.85rem 1rem;color:#E2E8F0;font-size:0.9rem;margin-bottom:0.75rem;">{html.escape(transcript)}</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.caption("No transcript recorded for this question.")
                st.markdown("**Feedback**")
                st.write(item.get("feedback", "Insufficient transcript evidence."))
                if item.get("ai_sample_answer"):
                    st.markdown("**Suggested Improved Answer (AI-generated example)**")
                    st.info(item["ai_sample_answer"])

    recs = report.get("recommendations") or []
    if recs:
        st.markdown("### Learning Recommendations & Next Steps")
        with st.container(border=True):
            for idx, item in enumerate(recs, start=1):
                st.markdown(
                    f'<div style="display:flex;gap:0.65rem;align-items:flex-start;margin:0.45rem 0;">'
                    f'<span class="iv-badge iv-badge-purple" style="padding:0.15rem 0.5rem;">{idx}</span>'
                    f'<span style="color:#CBD5E1;font-size:0.91rem;line-height:1.5;">{html.escape(str(item))}</span></div>',
                    unsafe_allow_html=True,
                )

    limitations = report.get("limitations") or []
    if limitations:
        st.markdown("### Evaluation Limitations")
        for item in limitations:
            st.warning(item)
