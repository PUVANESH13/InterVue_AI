"""Interview Setup — Upload Resume, Paste JD, Analyse, Review & Generate Questions (FR-04 to FR-07)."""

import streamlit as st

from ui import render_footer, render_navbar, render_page_header, render_stepper, skill_pills_html
from utils import api_request, require_auth

st.set_page_config(
    page_title="Interview Setup — InterVue AI",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

render_navbar(active_page="setup")
user = require_auth()

analysis = st.session_state.get("latest_analysis")
current_step = 2 if analysis else 1

render_page_header(
    title="Interview Setup",
    subtitle="Upload your resume and target job description to build a factual, personalized mock interview.",
    badge="Setup Wizard",
)
render_stepper(current_step)

# ------------------------------------------------------------------
# Step 1: Inputs & Upload
# ------------------------------------------------------------------
with st.container(border=True):
    st.markdown("#### 1. Candidate Details, Resume & Job Description")
    col_n, col_r = st.columns(2, gap="medium")
    with col_n:
        candidate_name = st.text_input(
            "Your Display Name",
            value=st.session_state.get("setup_candidate_name") or user.get("display_name", ""),
            placeholder="Your name",
        )
    with col_r:
        job_title = st.text_input(
            "Target Job Title",
            value=st.session_state.get("setup_job_title") or "",
            placeholder="e.g., Junior Python Backend Developer",
        )

    uploaded_file = st.file_uploader(
        "Upload Resume (PDF or DOCX only)",
        type=["pdf", "docx"],
        help="Scanned image PDFs cannot be parsed; upload a text-based PDF or Word DOCX file.",
    )
    jd_text = st.text_area(
        "Paste Job Description",
        height=190,
        placeholder="Paste the full job description including responsibilities and required skills...",
    )

    st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)
    if st.button("Analyse Resume + JD", type="primary", icon=":material/auto_awesome:"):
        if not candidate_name.strip():
            st.error("Please enter your display name.")
        elif not job_title.strip():
            st.error("Please enter your target job title.")
        elif not uploaded_file:
            st.error("Please upload a PDF or DOCX resume.")
        elif len(jd_text.strip()) < 20:
            st.error("Please paste a valid job description (at least 20 characters).")
        else:
            st.session_state["setup_candidate_name"] = candidate_name.strip()
            st.session_state["setup_job_title"] = job_title.strip()

            with st.spinner("Uploading and parsing your resume..."):
                files = {
                    "file": (
                        uploaded_file.name,
                        uploaded_file.getvalue(),
                        uploaded_file.type or "application/octet-stream",
                    )
                }
                up_ok, up_data, _ = api_request("POST", "/api/v1/resumes", files=files, auth=True)

            if not up_ok:
                st.error(up_data)
            else:
                st.session_state["latest_resume"] = up_data
                with st.spinner("Analysing resume and job description with Groq AI..."):
                    an_ok, an_data, _ = api_request(
                        "POST",
                        "/api/v1/analysis",
                        json_body={
                            "resume_id": up_data["id"],
                            "job_title": job_title.strip(),
                            "description_text": jd_text.strip(),
                        },
                        auth=True,
                        timeout=90.0,
                    )
                if not an_ok:
                    st.error(an_data)
                else:
                    st.session_state["latest_analysis"] = an_data
                    st.success("Analysis complete! Review the extracted details below.")
                    st.rerun()

# ------------------------------------------------------------------
# Step 2: Review Analysis Summary
# ------------------------------------------------------------------
if analysis:
    st.markdown("<div style='height:1.1rem;'></div>", unsafe_allow_html=True)
    st.markdown("### 2. Review Resume & JD Analysis")
    st.info(analysis.get("disclaimer", "Preparation guidance only, not a hiring probability."))

    ra = analysis.get("resume_analysis") or {}
    ja = analysis.get("jd_analysis") or {}
    ms = analysis.get("match_summary") or {}

    col_r, col_j = st.columns(2, gap="medium")
    with col_r:
        with st.container(border=True):
            st.markdown("#### Extracted Resume Facts")
            if ra.get("summary"):
                st.write(ra["summary"])
            st.markdown("**Technical Skills**")
            st.markdown(skill_pills_html(ra.get("technical_skills"), "purple"), unsafe_allow_html=True)
            st.markdown("**Frameworks & Tools**")
            st.markdown(skill_pills_html(ra.get("frameworks_and_tools"), "blue"), unsafe_allow_html=True)
            st.write("**Education:**", "; ".join(ra.get("education") or []) or "Not stated")
            st.write("**Certifications:**", ", ".join(ra.get("certifications") or []) or "Not stated")
            projects = ra.get("projects") or []
            if projects:
                st.markdown("**Projects**")
                for p in projects:
                    if isinstance(p, dict):
                        st.markdown(f"- **{p.get('name', 'Project')}**: {p.get('description', '')}")
            missing = ra.get("missing_information") or []
            if missing:
                st.caption("Missing / not stated on resume: " + ", ".join(missing))

    with col_j:
        with st.container(border=True):
            st.markdown("#### Job Description Breakdown")
            st.markdown("**Required Skills**")
            st.markdown(skill_pills_html(ja.get("required_skills"), "blue"), unsafe_allow_html=True)
            st.markdown("**Preferred Skills**")
            st.markdown(skill_pills_html(ja.get("preferred_skills"), "slate"), unsafe_allow_html=True)
            st.write("**Experience:**", ja.get("experience_requirements", "Not stated"))
            resp = ja.get("responsibilities") or []
            if resp:
                st.markdown("**Key Responsibilities**")
                for item in resp[:8]:
                    st.markdown(f"- {item}")

    with st.container(border=True):
        st.markdown("#### Preparation Match Summary")
        m1, m2 = st.columns(2, gap="medium")
        with m1:
            st.markdown("**Matching Skills**")
            st.markdown(skill_pills_html(ms.get("matching_skills"), "green"), unsafe_allow_html=True)
        with m2:
            st.markdown("**Missing / Unclear Skills to Prepare**")
            st.markdown(skill_pills_html(ms.get("missing_or_unclear_skills"), "amber"), unsafe_allow_html=True)
        if ms.get("topics_to_explore"):
            st.markdown("**Topics to Explore**")
            st.markdown(skill_pills_html(ms["topics_to_explore"], "purple"), unsafe_allow_html=True)
        if ms.get("preparation_notes"):
            st.caption(ms["preparation_notes"])

    # ------------------------------------------------------------------
    # Step 3: Generate 15–25 Personalized Questions
    # ------------------------------------------------------------------
    st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown("### 3. Generate Personalized Interview Questions")
        question_count = st.slider(
            "Number of base interview questions",
            min_value=15,
            max_value=25,
            value=18,
            help="Between 15 and 25 tailored questions. Follow-up questions may be added during the interview.",
        )
        if st.button("Generate Questions & Continue", type="primary", icon=":material/arrow_forward:"):
            with st.spinner("Generating 15–25 personalized interview questions with Groq AI..."):
                ok, data, _ = api_request(
                    "POST",
                    "/api/v1/interviews",
                    json_body={
                        "resume_id": analysis["resume_id"],
                        "job_description_id": analysis["job_description_id"],
                        "candidate_name": st.session_state.get("setup_candidate_name") or user.get("display_name", "Candidate"),
                        "job_title": analysis["job_title"],
                        "question_count": question_count,
                    },
                    auth=True,
                    timeout=90.0,
                )
            if not ok:
                st.error(data)
            else:
                st.session_state["active_interview_id"] = data["session"]["id"]
                st.success(f"Created interview with {len(data.get('questions', []))} personalized questions!")
                st.switch_page("pages/5_Interview_Preparation.py")

render_footer()
