"""Interview Room — Live Beyond Presence Avatar, Progress, Transcripts & Controls (FR-09 to FR-11)."""

import html

import streamlit as st
import streamlit.components.v1 as components

from ui import render_footer, render_kpi_card, render_navbar, render_page_header, status_badge_html
from utils import api_request, require_auth

st.set_page_config(
    page_title="Interview Room — InterVue AI",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

render_navbar(active_page="room")
require_auth()

interview_id = st.session_state.get("active_interview_id")
if not interview_id:
    render_page_header(
        title="Interview Room",
        subtitle="Your live studio with the Beyond Presence 3D AI interviewer.",
        badge="Live Studio",
    )
    with st.container(border=True):
        st.markdown(
            """<div style="text-align:center;padding:2rem 1rem;">
<span class="iv-badge iv-badge-amber">No active session</span>
<h3 style="margin:0.85rem 0 0.35rem 0;">No active interview room open</h3>
<p style="color:#94A3B8;font-size:0.93rem;">Open an active interview from your Dashboard or prepare a new session.</p>
</div>""",
            unsafe_allow_html=True,
        )
        _, bcol, _ = st.columns([1.4, 1.2, 1.4])
        with bcol:
            if st.button("Go to Dashboard", type="primary", icon=":material/dashboard:", use_container_width=True):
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
answers = detail.get("answers") or []
answered_ids = {a["question_id"] for a in answers}
unanswered = [q for q in questions if q["id"] not in answered_ids]
embed_url = session.get("provider_embed_url")
agent_id = session.get("provider_session_id")

# Header & status strip
render_page_header(
    title=session["job_title"],
    subtitle="Speak naturally with your 3D AI interviewer. Sync transcripts as you progress through your question plan.",
    badge="Live Interview Studio",
)

s1, s2, s3, s4 = st.columns(4, gap="medium")
with s1:
    render_kpi_card("Status", str(session["status"]).replace("_", " ").title(), "Active practice session", "linear-gradient(90deg,#7C5CFF,#A78BFA)")
with s2:
    render_kpi_card("Avatar Engine", "Connected" if embed_url else "Offline", "Beyond Presence 3D", "linear-gradient(90deg,#10B981,#34D399)" if embed_url else "linear-gradient(90deg,#EF4444,#F87171)")
with s3:
    render_kpi_card("Progress", f"{len(answers)} / {len(questions)}", "Questions answered", "linear-gradient(90deg,#3B82F6,#60A5FA)")
with s4:
    render_kpi_card("Follow-ups", str(session.get("followup_count", 0)), "Adaptive Groq probes", "linear-gradient(90deg,#8B5CF6,#3B82F6)")

if questions:
    st.markdown("<div style='height:0.55rem;'></div>", unsafe_allow_html=True)
    st.progress(min(len(answers) / len(questions), 1.0))

st.markdown("<div style='height:0.75rem;'></div>", unsafe_allow_html=True)

# Guard: never pretend a static image is a live avatar
if not embed_url or not agent_id:
    with st.container(border=True):
        st.error(
            "The live Beyond Presence avatar session is not active for this interview. "
            "Please return to Interview Preparation to initialize the avatar before starting."
        )
        if st.button("Go to Interview Preparation", type="primary", icon=":material/settings:"):
            st.switch_page("pages/5_Interview_Preparation.py")
    render_footer()
    st.stop()

left, right = st.columns([3, 2], gap="large")

with left:
    st.markdown("#### Live Beyond Presence 3D Avatar")
    st.caption(
        "Click inside the avatar window to begin speaking and allow browser microphone permission. "
        "Voice output and lip synchronization stream directly from Beyond Presence."
    )
    components.html(
        f'<div style="border:1px solid rgba(124,92,255,0.34);border-radius:16px;overflow:hidden;background:#070B14;box-shadow:0 18px 50px rgba(0,0,0,0.45);">'
        f'<iframe src="{embed_url}" width="100%" height="560" '
        'allow="camera; microphone; fullscreen" frameborder="0" '
        'style="display:block;border:none;"></iframe></div>',
        height=575,
    )
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:0.65rem;flex-wrap:wrap;margin-top:0.4rem;">'
        f'{status_badge_html(session["status"])}'
        f'<span style="color:#64748B;font-size:0.78rem;">Agent ID: <code>{html.escape(str(agent_id))}</code> · Microphone managed by browser</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

with right:
    st.markdown("#### Current Question")
    current_q = unanswered[0] if unanswered else None
    if current_q:
        cat_label = str(current_q.get("category", "")).replace("_", " ").title()
        st.markdown(
            f"""<div class="iv-question-box">
<div style="display:flex;align-items:center;gap:0.5rem;margin-bottom:0.65rem;">
<span class="iv-badge iv-badge-purple">Q{current_q['question_order']}</span>
<span class="iv-badge iv-badge-blue">{html.escape(cat_label)}</span>
</div>
<div style="color:#F8FAFC;font-size:1.02rem;font-weight:500;line-height:1.58;">
{html.escape(str(current_q['question_text']))}
</div>
</div>""",
            unsafe_allow_html=True,
        )

        # Sync real transcripts from Beyond Presence Conversations API
        st.markdown("##### Transcript Capture")
        if st.button("Sync Transcript from Beyond Presence", icon=":material/sync:", use_container_width=True):
            with st.spinner("Fetching conversation messages from Beyond Presence..."):
                sync_ok, sync_data, _ = api_request(
                    "POST",
                    f"/api/v1/interviews/{interview_id}/sync-transcripts",
                    json_body={},
                    auth=True,
                )
            if not sync_ok:
                st.error(sync_data)
            else:
                st.success(
                    f"Synced {sync_data.get('synced_count', 0)} answer transcript(s) "
                    f"(conversation: {sync_data.get('conversation_id') or 'none yet'})."
                )
                st.rerun()

        with st.expander("Or save transcript text & check follow-up"):
            st.caption("Only submit actual words you spoke. InterVue AI will never fabricate an answer.")
            manual_transcript = st.text_area(
                "Your spoken answer transcript",
                key=f"ans_{current_q['id']}",
                height=120,
                placeholder="Paste or review your spoken answer transcript for this question...",
            )
            ask_followup = st.checkbox("Ask Groq if a follow-up question is helpful", value=True)
            if st.button("Save Answer & Next Question", icon=":material/save:", use_container_width=True):
                if not manual_transcript.strip():
                    st.warning("Transcript cannot be empty. Repeat your answer or skip if not captured.")
                else:
                    with st.spinner("Saving answer and checking follow-up..."):
                        ans_ok, ans_data, _ = api_request(
                            "POST",
                            f"/api/v1/interviews/{interview_id}/answers",
                            json_body={
                                "question_id": current_q["id"],
                                "transcript_text": manual_transcript.strip(),
                                "request_followup": ask_followup,
                            },
                            auth=True,
                        )
                    if not ans_ok:
                        st.error(ans_data)
                    else:
                        fq = ans_data.get("followup_question")
                        if fq:
                            st.info(f"**Follow-up added:** {fq['question_text']}")
                        else:
                            st.success("Answer saved.")
                        st.rerun()
    else:
        st.success("All planned questions have saved answers! You can evaluate your interview below.")

    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown("##### Finish Interview")
        st.caption("Syncs your latest transcripts and generates a full evidence-based Groq report.")
        if st.button("End & Evaluate Interview", type="primary", icon=":material/task_alt:", use_container_width=True):
            with st.spinner("Syncing latest transcripts and generating your feedback report with Groq..."):
                api_request(
                    "POST",
                    f"/api/v1/interviews/{interview_id}/sync-transcripts",
                    json_body={},
                    auth=True,
                )
                comp_ok, comp_data, _ = api_request(
                    "POST",
                    f"/api/v1/interviews/{interview_id}/complete",
                    auth=True,
                    timeout=120.0,
                )
            if not comp_ok:
                st.error(comp_data)
            else:
                st.session_state["selected_report_id"] = interview_id
                st.success("Report generated and saved!")
                st.switch_page("pages/7_Interview_Report.py")

        if st.button("Exit Early (Save Partial Status)", icon=":material/exit_to_app:", use_container_width=True):
            c_ok, c_data, _ = api_request(
                "POST", f"/api/v1/interviews/{interview_id}/cancel", auth=True
            )
            if c_ok:
                st.warning("Interview ended early. Your partial answers are safely saved.")
                st.switch_page("pages/3_Dashboard.py")
            else:
                st.error(c_data)

render_footer()
