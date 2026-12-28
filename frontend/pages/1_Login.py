"""Candidate Login Page (FR-02)."""

import streamlit as st

from ui import render_auth_header, render_navbar
from utils import api_request, init_session_state, is_authenticated, set_auth_session

st.set_page_config(
    page_title="Login — InterVue AI",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

init_session_state()
render_navbar(active_page="login", page_variant="auth")

st.markdown("<div style='height:1.1rem;'></div>", unsafe_allow_html=True)

_, center, _ = st.columns([1.15, 1.55, 1.15])
with center:
    with st.container(key="iv_auth_card"):
        render_auth_header(
            title="Welcome Back",
            subtitle="Continue your AI-powered interview preparation.",
        )

        if is_authenticated():
            st.success("You are already signed in.")
            if st.button("Go to Dashboard", type="primary", icon=":material/dashboard:", use_container_width=True):
                st.switch_page("pages/3_Dashboard.py")
        else:
            with st.form("login_form", clear_on_submit=False):
                email = st.text_input(
                    "Email Address",
                    placeholder="you@example.com",
                    autocomplete="email",
                )
                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter your password",
                    autocomplete="current-password",
                )
                st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)
                submitted = st.form_submit_button("Log In", type="primary", use_container_width=True)

            if submitted:
                normalized_email = email.strip().lower()
                if not normalized_email or not password:
                    st.error("Please enter both email and password.")
                elif "@" not in normalized_email or " " in normalized_email or "." not in normalized_email.split("@", 1)[1]:
                    st.error("Please enter a valid email address.")
                else:
                    with st.spinner("Signing you in..."):
                        ok, data, _ = api_request(
                            "POST",
                            "/api/v1/auth/login",
                            json_body={"email": normalized_email, "password": password},
                        )
                    if ok and isinstance(data, dict) and set_auth_session(
                        data.get("user") or {},
                        data.get("access_token") or "",
                        data.get("refresh_token"),
                    ):
                        st.success("Signed in successfully!")
                        st.switch_page("pages/3_Dashboard.py")
                    else:
                        st.error(data if not ok else "Login failed. Please check your credentials.")

            st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

            with st.expander("Forgot password?"):
                reset_email = st.text_input(
                    "Registered email address",
                    placeholder="you@example.com",
                    key="reset_email",
                )
                if st.button("Send Password Reset Link", icon=":material/mail:", use_container_width=True):
                    if not reset_email.strip():
                        st.warning("Please enter your email address.")
                    else:
                        ok, data, _ = api_request(
                            "POST",
                            "/api/v1/auth/reset-password",
                            json_body={"email": reset_email.strip().lower()},
                        )
                        if ok:
                            st.success(data.get("message", "Password reset email sent if account exists."))
                        else:
                            st.error(data)

            st.markdown(
                '<div style="border-top:1px solid rgba(148,163,184,0.12);margin:1.15rem 0 0.85rem 0;"></div>'
                '<div style="text-align:center;color:#94A3B8;font-size:0.86rem;margin-bottom:0.45rem;">'
                'New to InterVue AI?'
                '</div>',
                unsafe_allow_html=True,
            )
            if st.button(
                "Create a candidate account →",
                key="login_to_signup",
                use_container_width=True,
            ):
                st.switch_page("pages/2_Sign_Up.py")

    st.markdown(
        '<p style="text-align:center;color:#64748B;font-size:0.78rem;margin-top:1.15rem;">'
        'Secured by Supabase Auth · Practice coaching tool, not a hiring system.'
        '</p>',
        unsafe_allow_html=True,
    )
