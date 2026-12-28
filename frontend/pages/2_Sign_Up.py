"""Candidate Sign Up Page (FR-02)."""

import streamlit as st

from ui import render_auth_header, render_navbar
from utils import api_request, init_session_state, is_authenticated, set_auth_session

st.set_page_config(
    page_title="Sign Up — InterVue AI",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

init_session_state()
render_navbar(active_page="signup", page_variant="auth")

st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

_, center, _ = st.columns([1.1, 1.65, 1.1])
with center:
    with st.container(key="iv_auth_card"):
        render_auth_header(
            title="Create Your Account",
            subtitle="Start private, AI-powered mock interview preparation.",
        )

        if is_authenticated():
            st.info("You are already signed in.")
            if st.button("Go to Dashboard", type="primary", icon=":material/dashboard:", use_container_width=True):
                st.switch_page("pages/3_Dashboard.py")
        else:
            with st.form("signup_form"):
                display_name = st.text_input(
                    "Full Name / Display Name",
                    placeholder="e.g., Alex Morgan",
                )
                email = st.text_input(
                    "Email Address",
                    placeholder="you@example.com",
                )
                c1, c2 = st.columns(2, gap="small")
                with c1:
                    password = st.text_input(
                        "Password",
                        type="password",
                        placeholder="Min. 6 characters",
                    )
                with c2:
                    confirm_password = st.text_input(
                        "Confirm Password",
                        type="password",
                        placeholder="Repeat password",
                    )
                consent = st.checkbox(
                    "I understand InterVue AI is a mock interview practice tool, not a hiring system, "
                    "and I consent to processing my uploaded resume and transcripts for feedback."
                )
                st.markdown("<div style='height:0.25rem;'></div>", unsafe_allow_html=True)
                submitted = st.form_submit_button("Create Account", type="primary", use_container_width=True)

            if submitted:
                normalized_name = display_name.strip()
                normalized_email = email.strip().lower()
                email_valid = (
                    "@" in normalized_email
                    and " " not in normalized_email
                    and "." in normalized_email.split("@", 1)[1]
                    and not normalized_email.startswith("@")
                )
                if not normalized_name or not normalized_email or not password:
                    st.error("Please fill out all required fields.")
                elif not email_valid:
                    st.error("Please enter a valid email address.")
                elif password != confirm_password:
                    st.error("Passwords do not match.")
                elif len(password) < 6:
                    st.error("Password must be at least 6 characters long.")
                elif not consent:
                    st.error("Please accept the privacy and practice-tool notice to continue.")
                else:
                    with st.spinner("Creating your private account..."):
                        ok, data, _ = api_request(
                            "POST",
                            "/api/v1/auth/signup",
                            json_body={
                                "display_name": normalized_name,
                                "email": normalized_email,
                                "password": password,
                            },
                        )
                    if not ok:
                        st.error(data)
                    elif isinstance(data, dict) and set_auth_session(
                        data.get("user") or {},
                        data.get("access_token") or "",
                        data.get("refresh_token"),
                    ):
                        st.success("Account created! Taking you to your dashboard...")
                        st.switch_page("pages/3_Dashboard.py")
                    else:
                        st.error(
                            "Your account could not be signed in automatically because no active session "
                            "was returned. Please try logging in."
                        )

            st.markdown(
                '<div style="border-top:1px solid rgba(148,163,184,0.12);margin:1.15rem 0 0.85rem 0;"></div>'
                '<div style="text-align:center;color:#94A3B8;font-size:0.86rem;margin-bottom:0.45rem;">'
                'Already have an account?'
                '</div>',
                unsafe_allow_html=True,
            )
            if st.button(
                "Log in to InterVue AI →",
                key="signup_to_login",
                use_container_width=True,
            ):
                st.switch_page("pages/1_Login.py")

    st.markdown(
        '<p style="text-align:center;color:#64748B;font-size:0.78rem;margin-top:1.15rem;">'
        'Your resumes and reports belong strictly to you · Protected by Row Level Security.'
        '</p>',
        unsafe_allow_html=True,
    )
