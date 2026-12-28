"""Shared UI design system, sticky top navigation bar, and reusable SaaS components.

Built purely with Streamlit components and scoped custom CSS — no external JS
framework and no multi-page href reloads (preserves Supabase session state).
"""

from __future__ import annotations

import html
from typing import Any

import altair as alt
import pandas as pd
import streamlit as st

# SVG logo mark (rounded gradient badge + clean audio waveform glyph)
LOGO_SVG_DATA_URI = (
    "data:image/svg+xml,"
    "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 36 36' fill='none'%3E"
    "%3Cdefs%3E%3ClinearGradient id='g' x1='0' y1='0' x2='36' y2='36' gradientUnits='userSpaceOnUse'%3E"
    "%3Cstop offset='0%25' stop-color='%237C5CFF'/%3E%3Cstop offset='100%25' stop-color='%233B82F6'/%3E"
    "%3C/linearGradient%3E%3C/defs%3E"
    "%3Crect width='36' height='36' rx='10' fill='url(%23g)'/%3E"
    "%3Crect x='9.5' y='14' width='3' height='8' rx='1.5' fill='white'/%3E"
    "%3Crect x='14.5' y='9.5' width='3' height='17' rx='1.5' fill='white'/%3E"
    "%3Crect x='19.5' y='12.5' width='3' height='11' rx='1.5' fill='white'/%3E"
    "%3Crect x='24.5' y='15.5' width='3' height='5' rx='1.5' fill='white' opacity='0.9'/%3E"
    "%3C/svg%3E"
)

LOGO_INLINE_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" width="38" height="38" viewBox="0 0 36 36" fill="none">
  <defs>
    <linearGradient id="ivLogoGrad" x1="0" y1="0" x2="36" y2="36" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#7C5CFF"/>
      <stop offset="100%" stop-color="#3B82F6"/>
    </linearGradient>
  </defs>
  <rect width="36" height="36" rx="10" fill="url(#ivLogoGrad)"/>
  <rect x="9.5" y="14" width="3" height="8" rx="1.5" fill="white"/>
  <rect x="14.5" y="9.5" width="3" height="17" rx="1.5" fill="white"/>
  <rect x="19.5" y="12.5" width="3" height="11" rx="1.5" fill="white"/>
  <rect x="24.5" y="15.5" width="3" height="5" rx="1.5" fill="white" opacity="0.9"/>
</svg>
"""

NAV_ITEMS: list[tuple[str, str, str, str]] = [
    # (page_id, label, target_path, tooltip)
    ("dashboard", "Dashboard", "pages/3_Dashboard.py", "Candidate Dashboard & History"),
    ("setup", "Interview Setup", "pages/4_Interview_Setup.py", "Upload Resume & Job Description"),
    ("preparation", "Preparation", "pages/5_Interview_Preparation.py", "Interview Preparation & Avatar Check"),
    ("room", "Interview Room", "pages/6_Interview_Room.py", "Live 3D Avatar Interview Room"),
    ("report", "Report", "pages/7_Interview_Report.py", "Interview Performance Report"),
    ("demo", "Demo", "pages/8_Demo.py", "Synthetic HR / Manager Demo"),
]


def _get_base_css(page_variant: str = "app") -> str:
    auth_bg = ""
    if page_variant == "auth":
        auth_bg = """
        .stApp {
            background-color: #070B14 !important;
            background-image:
                radial-gradient(ellipse 68% 55% at 22% 18%, rgba(124, 92, 255, 0.22), transparent 60%),
                radial-gradient(ellipse 58% 50% at 82% 82%, rgba(59, 130, 246, 0.16), transparent 60%),
                radial-gradient(ellipse 40% 35% at 50% 50%, rgba(99, 102, 241, 0.08), transparent 65%) !important;
        }
        [data-testid="stMainBlockContainer"],
        .block-container {
            max-width: 1120px !important;
            padding-top: 6.2rem !important;
            padding-bottom: 3rem !important;
        }
        """

    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

:root {{
    --iv-bg: #080C17;
    --iv-surface: rgba(15, 22, 41, 0.78);
    --iv-surface-solid: #0F1629;
    --iv-surface-hover: rgba(23, 33, 58, 0.92);
    --iv-input-bg: #0C1222;
    --iv-border: rgba(148, 163, 184, 0.14);
    --iv-border-strong: rgba(148, 163, 184, 0.24);
    --iv-primary: #7C5CFF;
    --iv-primary-hover: #8E73FF;
    --iv-accent-blue: #3B82F6;
    --iv-gradient: linear-gradient(135deg, #7C5CFF 0%, #3B82F6 100%);
    --iv-text: #F1F5F9;
    --iv-text-secondary: #94A3B8;
    --iv-text-muted: #64748B;
    --iv-success: #34D399;
    --iv-warning: #FBBF24;
    --iv-danger: #F87171;
    --iv-info: #60A5FA;
    --iv-radius-lg: 16px;
    --iv-radius-md: 12px;
    --iv-radius-sm: 10px;
}}

/* Global typography & deep dark canvas */
html, body, [class*="css"] {{
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    color: var(--iv-text);
}}

h1, h2, h3, h4 {{
    font-family: 'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    letter-spacing: -0.025em !important;
    color: var(--iv-text) !important;
}}

.stApp {{
    background-color: var(--iv-bg) !important;
    background-image:
        radial-gradient(ellipse 70% 45% at 15% -5%, rgba(124, 92, 255, 0.14), transparent 55%),
        radial-gradient(ellipse 55% 40% at 88% 4%, rgba(59, 130, 246, 0.10), transparent 55%),
        radial-gradient(ellipse 50% 40% at 50% 100%, rgba(124, 92, 255, 0.05), transparent 60%) !important;
    background-attachment: fixed !important;
}}

/* Hide Streamlit default sidebar and chrome completely */
[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"],
section[data-testid="stSidebar"] {{
    display: none !important;
    visibility: hidden !important;
    width: 0 !important;
    min-width: 0 !important;
}}

[data-testid="stHeader"],
[data-testid="stToolbar"],
[data-testid="stDecoration"],
[data-testid="stStatusWidget"],
#MainMenu,
footer {{
    display: none !important;
    height: 0 !important;
    visibility: hidden !important;
}}

/* Main container spacing beneath fixed navbar */
[data-testid="stMainBlockContainer"],
.block-container {{
    max-width: 1320px !important;
    padding-top: 5.5rem !important;
    padding-bottom: 3.5rem !important;
    padding-left: 1.75rem !important;
    padding-right: 1.75rem !important;
}}

/* Ensure top sticky/fixed bar is never clipped */
section.stMain,
[data-testid="stAppViewContainer"] {{
    overflow-x: hidden !important;
}}

/* ================================================================
   STICKY / FIXED HORIZONTAL TOP NAVIGATION BAR
   ================================================================ */
.st-key-iv_navbar {{
    position: fixed !important;
    top: 0 !important;
    left: 0 !important;
    right: 0 !important;
    z-index: 999 !important;
    width: 100% !important;
    height: 66px !important;
    background: rgba(8, 12, 23, 0.86) !important;
    backdrop-filter: blur(20px) saturate(165%) !important;
    -webkit-backdrop-filter: blur(20px) saturate(165%) !important;
    border-bottom: 1px solid rgba(148, 163, 184, 0.14) !important;
    box-shadow: 0 10px 36px rgba(0, 0, 0, 0.36) !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    padding: 0 1.5rem !important;
    margin: 0 !important;
}}

.st-key-iv_navbar > div,
.st-key-iv_nav_inner {{
    width: 100% !important;
    max-width: 1320px !important;
    display: flex !important;
    align-items: center !important;
    justify-content: space-between !important;
    gap: 1rem !important;
    margin: 0 auto !important;
}}

/* Left: brand logo button */
.st-key-iv_nav_brand {{
    flex: 0 0 auto !important;
    width: auto !important;
}}

.st-key-iv_nav_brand button {{
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 0.3rem 0.45rem 0.3rem 0.1rem !important;
    min-height: 40px !important;
    display: inline-flex !important;
    align-items: center !important;
    gap: 0.65rem !important;
    cursor: pointer !important;
    transition: opacity 0.18s ease, transform 0.18s ease !important;
}}

.st-key-iv_nav_brand button::before {{
    content: "";
    display: inline-block;
    width: 32px;
    height: 32px;
    border-radius: 9px;
    flex-shrink: 0;
    background-image: url("{LOGO_SVG_DATA_URI}");
    background-size: contain;
    background-repeat: no-repeat;
    background-position: center;
    box-shadow: 0 4px 16px rgba(124, 92, 255, 0.38);
}}

.st-key-iv_nav_brand button p {{
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
    font-size: 1.08rem !important;
    font-weight: 800 !important;
    letter-spacing: -0.03em !important;
    background: linear-gradient(120deg, #FFFFFF 0%, #E2E8F0 55%, #A78BFA 100%) !important;
    -webkit-background-clip: text !important;
    -webkit-text-fill-color: transparent !important;
    white-space: nowrap !important;
    margin: 0 !important;
}}

.st-key-iv_nav_brand button:hover {{
    opacity: 0.92 !important;
    transform: translateY(-1px) !important;
    background: transparent !important;
}}

/* Center: horizontal nav links */
.st-key-iv_nav_links {{
    flex: 1 1 auto !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    gap: 0.25rem !important;
    flex-wrap: nowrap !important;
    width: auto !important;
}}

.st-key-iv_nav_links button {{
    background: transparent !important;
    border: 1px solid transparent !important;
    box-shadow: none !important;
    border-radius: 10px !important;
    padding: 0.42rem 0.78rem !important;
    min-height: 36px !important;
    color: #94A3B8 !important;
    white-space: nowrap !important;
    transition: all 0.18s ease !important;
    position: relative !important;
}}

.st-key-iv_nav_links button p {{
    font-size: 0.87rem !important;
    font-weight: 500 !important;
    color: inherit !important;
    white-space: nowrap !important;
    margin: 0 !important;
}}

.st-key-iv_nav_links button:hover {{
    background: rgba(148, 163, 184, 0.10) !important;
    color: #F8FAFC !important;
    border-color: rgba(148, 163, 184, 0.14) !important;
    transform: translateY(-1px) !important;
}}

/* Active nav item highlight */
[class*="st-key-iv_nav_item_active_"] button,
.st-key-iv_nav_login_active button {{
    background: rgba(124, 92, 255, 0.18) !important;
    border: 1px solid rgba(124, 92, 255, 0.46) !important;
    color: #FFFFFF !important;
    box-shadow: 0 0 20px rgba(124, 92, 255, 0.22), inset 0 -2px 0 #7C5CFF !important;
}}

[class*="st-key-iv_nav_item_active_"] button p,
.st-key-iv_nav_login_active button p {{
    color: #FFFFFF !important;
    font-weight: 600 !important;
}}

/* Right: auth / profile / mobile menu */
.st-key-iv_nav_right {{
    flex: 0 0 auto !important;
    display: flex !important;
    align-items: center !important;
    justify-content: flex-end !important;
    gap: 0.5rem !important;
    width: auto !important;
}}

.st-key-iv_nav_desktop_auth {{
    display: flex !important;
    align-items: center !important;
    gap: 0.5rem !important;
    width: auto !important;
}}

.st-key-iv_nav_login button {{
    background: transparent !important;
    border: 1px solid rgba(148, 163, 184, 0.22) !important;
    border-radius: 10px !important;
    padding: 0.4rem 0.9rem !important;
    min-height: 36px !important;
    color: #E2E8F0 !important;
    box-shadow: none !important;
    transition: all 0.18s ease !important;
}}

.st-key-iv_nav_login button p {{
    font-size: 0.86rem !important;
    font-weight: 500 !important;
    white-space: nowrap !important;
}}

.st-key-iv_nav_login button:hover {{
    border-color: rgba(124, 92, 255, 0.5) !important;
    background: rgba(124, 92, 255, 0.10) !important;
    color: #FFFFFF !important;
}}

.st-key-iv_nav_signup button,
.st-key-iv_nav_signup_active button {{
    background: var(--iv-gradient) !important;
    border: 1px solid rgba(255, 255, 255, 0.16) !important;
    border-radius: 10px !important;
    padding: 0.4rem 0.98rem !important;
    min-height: 36px !important;
    color: #FFFFFF !important;
    box-shadow: 0 4px 18px rgba(124, 92, 255, 0.36) !important;
    transition: all 0.18s ease !important;
}}

.st-key-iv_nav_signup button p,
.st-key-iv_nav_signup_active button p {{
    font-size: 0.86rem !important;
    font-weight: 600 !important;
    color: #FFFFFF !important;
    white-space: nowrap !important;
}}

.st-key-iv_nav_signup button:hover,
.st-key-iv_nav_signup_active button:hover {{
    box-shadow: 0 6px 24px rgba(124, 92, 255, 0.5) !important;
    transform: translateY(-1px) !important;
}}

/* Signed-in profile popover chip */
.st-key-iv_nav_profile button {{
    background: rgba(15, 22, 41, 0.9) !important;
    border: 1px solid rgba(148, 163, 184, 0.22) !important;
    border-radius: 999px !important;
    padding: 0.36rem 0.85rem !important;
    min-height: 36px !important;
    color: #F1F5F9 !important;
    white-space: nowrap !important;
    transition: all 0.18s ease !important;
}}

.st-key-iv_nav_profile button:hover {{
    border-color: rgba(124, 92, 255, 0.55) !important;
    background: rgba(124, 92, 255, 0.14) !important;
}}

.st-key-iv_nav_logout_btn button {{
    background: rgba(239, 68, 68, 0.08) !important;
    border: 1px solid rgba(239, 68, 68, 0.25) !important;
    border-radius: 10px !important;
    padding: 0.36rem 0.72rem !important;
    min-height: 36px !important;
    color: #FCA5A5 !important;
    transition: all 0.18s ease !important;
}}

.st-key-iv_nav_logout_btn button:hover {{
    background: rgba(239, 68, 68, 0.18) !important;
    border-color: rgba(239, 68, 68, 0.45) !important;
    color: #FEE2E2 !important;
}}

/* Mobile hamburger button */
.st-key-iv_nav_hamburger button {{
    background: rgba(15, 22, 41, 0.92) !important;
    border: 1px solid rgba(148, 163, 184, 0.22) !important;
    border-radius: 10px !important;
    padding: 0.4rem 0.65rem !important;
    min-height: 38px !important;
    color: #F1F5F9 !important;
}}

/* Prevent navbar inner wrappers from shrinking badly */
.st-key-iv_navbar [data-testid="stElementContainer"] {{
    width: auto !important;
}}

.st-key-iv_navbar [data-testid="stHorizontalBlock"],
.st-key-iv_navbar .stHorizontalBlock {{
    align-items: center !important;
}}

/* Responsive breakpoints */
@media (min-width: 1025px) {{
    .st-key-iv_nav_mobile {{
        display: none !important;
    }}
}}

@media (max-width: 1024px) {{
    .st-key-iv_nav_links,
    .st-key-iv_nav_desktop_auth {{
        display: none !important;
    }}
    .st-key-iv_nav_mobile {{
        display: flex !important;
        align-items: center !important;
    }}
    [data-testid="stMainBlockContainer"],
    .block-container {{
        padding-left: 1rem !important;
        padding-right: 1rem !important;
        padding-top: 5.2rem !important;
    }}
    .st-key-iv_navbar {{
        padding: 0 1rem !important;
    }}
}}

/* ================================================================
   GLOBAL BUTTONS, INPUTS, CARDS, TABS, EXPANDERS
   ================================================================ */
.stButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"],
.stFormSubmitButton > button {{
    background: var(--iv-gradient) !important;
    color: #FFFFFF !important;
    border: 1px solid rgba(255, 255, 255, 0.14) !important;
    border-radius: var(--iv-radius-sm) !important;
    font-weight: 600 !important;
    padding: 0.58rem 1.25rem !important;
    box-shadow: 0 6px 22px rgba(124, 92, 255, 0.30) !important;
    transition: all 0.2s cubic-bezier(0.22, 1, 0.36, 1) !important;
}}

.stButton > button[kind="primary"]:hover,
.stFormSubmitButton > button:hover {{
    box-shadow: 0 10px 28px rgba(124, 92, 255, 0.45) !important;
    transform: translateY(-1px) !important;
    border-color: rgba(255, 255, 255, 0.26) !important;
}}

.stButton > button[kind="secondary"] {{
    background: rgba(15, 22, 41, 0.85) !important;
    color: #E2E8F0 !important;
    border: 1px solid var(--iv-border-strong) !important;
    border-radius: var(--iv-radius-sm) !important;
    font-weight: 500 !important;
    padding: 0.52rem 1.05rem !important;
    transition: all 0.18s ease !important;
}}

.stButton > button[kind="secondary"]:hover {{
    background: var(--iv-surface-hover) !important;
    border-color: rgba(124, 92, 255, 0.5) !important;
    color: #FFFFFF !important;
    transform: translateY(-1px) !important;
}}

.stButton > button[kind="primary"]:disabled,
.stFormSubmitButton > button:disabled {{
    opacity: 0.48 !important;
    box-shadow: none !important;
    transform: none !important;
}}

/* Auth card styling */
.st-key-iv_auth_card {{
    background: rgba(13, 19, 36, 0.82) !important;
    backdrop-filter: blur(22px) !important;
    -webkit-backdrop-filter: blur(22px) !important;
    border: 1px solid rgba(148, 163, 184, 0.16) !important;
    border-radius: 20px !important;
    padding: 2.2rem 2.2rem 1.75rem 2.2rem !important;
    box-shadow: 0 24px 70px rgba(0, 0, 0, 0.52), 0 0 0 1px rgba(124, 92, 255, 0.08) !important;
}}

/* Glass container cards */
[data-testid="stVerticalBlockBorderWrapper"] {{
    background: var(--iv-surface) !important;
    border: 1px solid var(--iv-border) !important;
    border-radius: var(--iv-radius-lg) !important;
    box-shadow: 0 8px 30px rgba(0, 0, 0, 0.25) !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
}}

[data-testid="stVerticalBlockBorderWrapper"]:hover {{
    border-color: rgba(124, 92, 255, 0.28) !important;
}}

/* Inputs & Textareas */
div[data-baseweb="input"] > div,
div[data-baseweb="base-input"],
textarea,
div[data-baseweb="select"] > div {{
    background-color: var(--iv-input-bg) !important;
    border: 1px solid rgba(148, 163, 184, 0.18) !important;
    border-radius: var(--iv-radius-sm) !important;
    color: var(--iv-text) !important;
    transition: border-color 0.18s ease, box-shadow 0.18s ease !important;
}}

div[data-baseweb="input"] > div:focus-within,
textarea:focus,
div[data-baseweb="select"] > div:focus-within {{
    border-color: var(--iv-primary) !important;
    box-shadow: 0 0 0 3px rgba(124, 92, 255, 0.22) !important;
}}

input::placeholder,
textarea::placeholder {{
    color: #64748B !important;
}}

label[data-testid="stWidgetLabel"] p {{
    color: #CBD5E1 !important;
    font-size: 0.87rem !important;
    font-weight: 500 !important;
}}

/* File uploader */
[data-testid="stFileUploaderDropzone"] {{
    background: rgba(12, 18, 34, 0.85) !important;
    border: 1.5px dashed rgba(124, 92, 255, 0.42) !important;
    border-radius: var(--iv-radius-md) !important;
    padding: 1.4rem !important;
    transition: border-color 0.2s ease, background 0.2s ease !important;
}}

[data-testid="stFileUploaderDropzone"]:hover {{
    border-color: rgba(124, 92, 255, 0.78) !important;
    background: rgba(124, 92, 255, 0.06) !important;
}}

/* Form clean reset (inside auth card avoid double border) */
.st-key-iv_auth_card [data-testid="stForm"] {{
    border: none !important;
    padding: 0 !important;
    background: transparent !important;
}}

[data-testid="stForm"] {{
    border: 1px solid var(--iv-border) !important;
    border-radius: var(--iv-radius-lg) !important;
    background: var(--iv-surface) !important;
    padding: 1.4rem !important;
}}

/* Expanders */
[data-testid="stExpander"] {{
    background: rgba(13, 19, 36, 0.72) !important;
    border: 1px solid var(--iv-border) !important;
    border-radius: var(--iv-radius-md) !important;
    overflow: hidden !important;
}}

[data-testid="stExpander"] summary {{
    font-weight: 600 !important;
    color: #E2E8F0 !important;
    padding: 0.75rem 1rem !important;
}}

/* Tabs */
div[data-baseweb="tab-list"] {{
    gap: 0.45rem !important;
    border-bottom: 1px solid var(--iv-border) !important;
    padding-bottom: 0.25rem !important;
}}

button[data-baseweb="tab"] {{
    background: transparent !important;
    border-radius: 10px 10px 0 0 !important;
    color: #94A3B8 !important;
    font-weight: 500 !important;
    padding: 0.55rem 1rem !important;
    transition: all 0.16s ease !important;
}}

button[data-baseweb="tab"][aria-selected="true"] {{
    color: #FFFFFF !important;
    background: rgba(124, 92, 255, 0.14) !important;
}}

div[data-baseweb="tab-highlight"] {{
    background: var(--iv-gradient) !important;
    height: 2.5px !important;
    border-radius: 2px !important;
}}

/* Metrics */
[data-testid="stMetric"] {{
    background: rgba(15, 22, 41, 0.76) !important;
    border: 1px solid var(--iv-border) !important;
    border-radius: var(--iv-radius-md) !important;
    padding: 1rem 1.15rem !important;
}}

[data-testid="stMetricLabel"] p {{
    color: #94A3B8 !important;
    font-size: 0.8rem !important;
    font-weight: 500 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.04em !important;
}}

[data-testid="stMetricValue"] {{
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
    font-weight: 700 !important;
    color: #F8FAFC !important;
}}

/* Progress bar */
[data-testid="stProgress"] > div > div > div {{
    background: var(--iv-gradient) !important;
    border-radius: 999px !important;
}}

[data-testid="stProgress"] > div > div {{
    background: rgba(148, 163, 184, 0.14) !important;
    border-radius: 999px !important;
}}

/* Subtle dividers */
hr {{
    border: none !important;
    border-top: 1px solid rgba(148, 163, 184, 0.12) !important;
    margin: 1.5rem 0 !important;
}}

/* Alerts softened for dark theme */
[data-testid="stAlert"] {{
    border-radius: var(--iv-radius-md) !important;
    border: 1px solid rgba(148, 163, 184, 0.16) !important;
    backdrop-filter: blur(8px) !important;
}}

/* Page link styling */
[data-testid="stPageLink"] a {{
    border-radius: var(--iv-radius-sm) !important;
    color: #A5B4FC !important;
    font-weight: 500 !important;
    transition: all 0.16s ease !important;
}}

[data-testid="stPageLink"] a:hover {{
    background: rgba(124, 92, 255, 0.14) !important;
    color: #FFFFFF !important;
}}

/* Popover menu styling */
[data-testid="stPopoverBody"] {{
    background: #0F1629 !important;
    border: 1px solid rgba(148, 163, 184, 0.2) !important;
    border-radius: 14px !important;
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.6) !important;
    padding: 0.75rem !important;
}}

/* Danger delete button tweak */
[class*="st-key-del_"] button {{
    background: rgba(239, 68, 68, 0.08) !important;
    border: 1px solid rgba(239, 68, 68, 0.24) !important;
    color: #FCA5A5 !important;
}}

[class*="st-key-del_"] button:hover {{
    background: rgba(239, 68, 68, 0.20) !important;
    border-color: rgba(239, 68, 68, 0.5) !important;
    color: #FEE2E2 !important;
}}

/* Custom reusable component classes */
.iv-badge {{
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    padding: 0.28rem 0.78rem;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.02em;
    border: 1px solid transparent;
    white-space: nowrap;
}}

.iv-badge-purple {{
    background: rgba(124, 92, 255, 0.16);
    color: #C4B5FD;
    border-color: rgba(124, 92, 255, 0.34);
}}

.iv-badge-blue {{
    background: rgba(59, 130, 246, 0.15);
    color: #93C5FD;
    border-color: rgba(59, 130, 246, 0.32);
}}

.iv-badge-green {{
    background: rgba(16, 185, 129, 0.14);
    color: #6EE7B7;
    border-color: rgba(16, 185, 129, 0.32);
}}

.iv-badge-amber {{
    background: rgba(245, 158, 11, 0.14);
    color: #FCD34D;
    border-color: rgba(245, 158, 11, 0.30);
}}

.iv-badge-red {{
    background: rgba(239, 68, 68, 0.14);
    color: #FCA5A5;
    border-color: rgba(239, 68, 68, 0.30);
}}

.iv-badge-slate {{
    background: rgba(148, 163, 184, 0.12);
    color: #CBD5E1;
    border-color: rgba(148, 163, 184, 0.22);
}}

.iv-kpi-card {{
    background: linear-gradient(160deg, rgba(17, 25, 48, 0.88) 0%, rgba(12, 18, 34, 0.88) 100%);
    border: 1px solid rgba(148, 163, 184, 0.14);
    border-radius: 16px;
    padding: 1.25rem 1.35rem;
    position: relative;
    overflow: hidden;
    height: 100%;
    transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
}}

.iv-kpi-card:hover {{
    transform: translateY(-2px);
    border-color: rgba(124, 92, 255, 0.38);
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.34);
}}

.iv-kpi-accent {{
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 2px;
    opacity: 0.9;
}}

.iv-kpi-label {{
    color: #94A3B8;
    font-size: 0.78rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-bottom: 0.65rem;
}}

.iv-kpi-value {{
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
    font-size: 1.95rem;
    font-weight: 800;
    color: #F8FAFC;
    line-height: 1.15;
    letter-spacing: -0.03em;
}}

.iv-kpi-sub {{
    color: #64748B;
    font-size: 0.81rem;
    margin-top: 0.45rem;
}}

.iv-glass-card {{
    background: rgba(15, 22, 41, 0.76);
    border: 1px solid rgba(148, 163, 184, 0.13);
    border-radius: 16px;
    padding: 1.45rem 1.5rem;
    height: 100%;
    transition: border-color 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
}}

.iv-glass-card:hover {{
    border-color: rgba(124, 92, 255, 0.34);
    transform: translateY(-2px);
    box-shadow: 0 14px 36px rgba(0, 0, 0, 0.3);
}}

.iv-step-num {{
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 0.76rem;
    font-weight: 800;
    color: #A78BFA;
    background: rgba(124, 92, 255, 0.14);
    border: 1px solid rgba(124, 92, 255, 0.3);
    border-radius: 8px;
    padding: 0.22rem 0.56rem;
    display: inline-block;
    margin-bottom: 0.8rem;
    letter-spacing: 0.05em;
}}

.iv-hero {{
    text-align: center;
    padding: 2.2rem 1rem 1.8rem 1rem;
    max-width: 820px;
    margin: 0 auto;
}}

.iv-hero-title {{
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
    font-size: clamp(2.15rem, 4.4vw, 3.35rem);
    font-weight: 800;
    line-height: 1.12;
    letter-spacing: -0.035em;
    color: #F8FAFC;
    margin: 1rem 0 1rem 0;
}}

.iv-gradient-text {{
    background: linear-gradient(125deg, #A78BFA 0%, #60A5FA 52%, #38BDF8 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}}

.iv-hero-sub {{
    color: #94A3B8;
    font-size: 1.06rem;
    line-height: 1.65;
    max-width: 650px;
    margin: 0 auto 1.25rem auto;
}}

.iv-page-header {{
    margin-bottom: 1.25rem;
}}

.iv-page-title {{
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
    font-size: 1.9rem;
    font-weight: 800;
    letter-spacing: -0.03em;
    color: #F8FAFC;
    margin: 0.25rem 0 0.35rem 0;
}}

.iv-page-sub {{
    color: #94A3B8;
    font-size: 0.95rem;
    margin: 0;
}}

.iv-pill-list {{
    display: flex;
    flex-wrap: wrap;
    gap: 0.42rem;
    margin: 0.45rem 0 0.65rem 0;
}}

.iv-stepper {{
    display: flex;
    align-items: center;
    gap: 0.75rem;
    margin: 0.85rem 0 1.35rem 0;
    flex-wrap: wrap;
}}

.iv-step-item {{
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    padding: 0.42rem 0.9rem;
    border-radius: 999px;
    font-size: 0.82rem;
    font-weight: 600;
    background: rgba(15, 22, 41, 0.8);
    border: 1px solid rgba(148, 163, 184, 0.16);
    color: #64748B;
}}

.iv-step-item.active {{
    background: rgba(124, 92, 255, 0.18);
    border-color: rgba(124, 92, 255, 0.5);
    color: #FFFFFF;
    box-shadow: 0 0 16px rgba(124, 92, 255, 0.22);
}}

.iv-step-item.done {{
    background: rgba(16, 185, 129, 0.14);
    border-color: rgba(16, 185, 129, 0.38);
    color: #6EE7B7;
}}

.iv-step-sep {{
    color: #334155;
    font-size: 0.9rem;
}}

.iv-avatar-initials {{
    width: 38px;
    height: 38px;
    border-radius: 999px;
    background: linear-gradient(135deg, #7C5CFF 0%, #3B82F6 100%);
    color: #FFFFFF;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-weight: 700;
    font-size: 0.9rem;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}}

.iv-studio-frame {{
    border: 1px solid rgba(124, 92, 255, 0.30);
    border-radius: 16px;
    overflow: hidden;
    background: #070B14;
    box-shadow: 0 16px 48px rgba(0, 0, 0, 0.45), 0 0 0 1px rgba(59, 130, 246, 0.10);
}}

.iv-question-box {{
    background: linear-gradient(155deg, rgba(124, 92, 255, 0.13) 0%, rgba(15, 22, 41, 0.92) 100%);
    border: 1px solid rgba(124, 92, 255, 0.32);
    border-radius: 14px;
    padding: 1.25rem 1.3rem;
    margin-bottom: 1rem;
}}

.iv-score-hero {{
    background: linear-gradient(145deg, rgba(124, 92, 255, 0.18) 0%, rgba(15, 22, 41, 0.92) 60%, rgba(59, 130, 246, 0.14) 100%);
    border: 1px solid rgba(124, 92, 255, 0.32);
    border-radius: 18px;
    padding: 1.5rem 1.7rem;
    margin-bottom: 1.25rem;
}}

.iv-footer-note {{
    text-align: center;
    color: #64748B;
    font-size: 0.78rem;
    padding-top: 1.5rem;
    border-top: 1px solid rgba(148, 163, 184, 0.10);
    margin-top: 2.2rem;
}}

{auth_bg}
</style>
"""


def render_html(markup: str) -> None:
    """Render HTML via Streamlit without CommonMark indented code-block issues.

    Stripping per-line leading whitespace and blank lines guarantees HTML blocks
    (including nested divs, headings, spans, and icons) always render as UI
    elements rather than raw code blocks.
    """
    cleaned = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def inject_theme(page_variant: str = "app") -> None:
    """Inject InterVue AI dark SaaS design system CSS."""
    render_html(_get_base_css(page_variant=page_variant))


def status_badge_html(status: str) -> str:
    """Return a clean colored pill badge for interview status."""
    norm = str(status or "created").lower().strip()
    label = norm.replace("_", " ").title()
    variant = {
        "completed": "iv-badge-green",
        "ready": "iv-badge-blue",
        "in_progress": "iv-badge-purple",
        "preparing": "iv-badge-amber",
        "created": "iv-badge-slate",
        "cancelled": "iv-badge-slate",
        "failed": "iv-badge-red",
    }.get(norm, "iv-badge-slate")
    return f'<span class="iv-badge {variant}">● {html.escape(label)}</span>'


def skill_pills_html(items: list[str] | None, variant: str = "purple") -> str:
    """Render a wrapped row of pill badges for skills/tags."""
    if not items:
        return '<span style="color:#64748B;font-size:0.86rem;">Not stated</span>'
    cls = f"iv-badge iv-badge-{variant}"
    pills = "".join(f'<span class="{cls}">{html.escape(str(item))}</span>' for item in items)
    return f'<div class="iv-pill-list">{pills}</div>'


def render_page_header(title: str, subtitle: str = "", badge: str = "") -> None:
    """Render a crisp SaaS page header with optional eyebrow badge."""
    badge_html = f'<div style="margin-bottom:0.45rem;"><span class="iv-badge iv-badge-purple">{html.escape(badge)}</span></div>' if badge else ""
    sub_html = f'<p class="iv-page-sub">{html.escape(subtitle)}</p>' if subtitle else ""
    render_html(
        f"""
        <div class="iv-page-header">
            {badge_html}
            <h1 class="iv-page-title">{html.escape(title)}</h1>
            {sub_html}
        </div>
        """
    )


def render_kpi_card(
    label: str,
    value: str,
    subtitle: str = "",
    accent: str = "linear-gradient(90deg, #7C5CFF, #3B82F6)",
) -> None:
    """Render a modern glass KPI metric card."""
    sub_html = f'<div class="iv-kpi-sub">{html.escape(subtitle)}</div>' if subtitle else ""
    render_html(
        f"""
        <div class="iv-kpi-card">
            <div class="iv-kpi-accent" style="background:{accent};"></div>
            <div class="iv-kpi-label">{html.escape(label)}</div>
            <div class="iv-kpi-value">{html.escape(value)}</div>
            {sub_html}
        </div>
        """
    )


def render_auth_header(title: str, subtitle: str) -> None:
    """Centered brand mark + heading for Login / Sign Up cards."""
    logo_img = (
        f'<img src="{LOGO_SVG_DATA_URI}" width="38" height="38" alt="InterVue AI" '
        'style="border-radius:10px;display:block;flex-shrink:0;box-shadow:0 4px 16px rgba(124,92,255,0.38);" />'
    )
    render_html(
        f"""
        <div style="text-align:center;margin-bottom:1.45rem;">
            <div style="display:inline-flex;align-items:center;gap:0.65rem;margin-bottom:1.05rem;">
                {logo_img}
                <span style="font-family:'Plus Jakarta Sans',sans-serif;font-size:1.32rem;font-weight:800;letter-spacing:-0.03em;color:#F8FAFC;">
                    InterVue <span style="background:linear-gradient(125deg,#A78BFA,#60A5FA);-webkit-background-clip:text;-webkit-text-fill-color:transparent;">AI</span>
                </span>
            </div>
            <h1 style="font-family:'Plus Jakarta Sans',sans-serif;font-size:1.75rem;font-weight:800;letter-spacing:-0.03em;margin:0 0 0.4rem 0;color:#F8FAFC;">
                {html.escape(title)}
            </h1>
            <p style="color:#94A3B8;font-size:0.93rem;margin:0;line-height:1.5;">
                {html.escape(subtitle)}
            </p>
        </div>
        """
    )


def render_stepper(current_step: int) -> None:
    """Render a 3-step horizontal setup indicator (1-indexed)."""
    steps = [
        (1, "Resume & JD"),
        (2, "Review Analysis"),
        (3, "Generate Questions"),
    ]
    parts: list[str] = []
    for idx, label in steps:
        if idx < current_step:
            cls = "iv-step-item done"
            prefix = "✓"
        elif idx == current_step:
            cls = "iv-step-item active"
            prefix = str(idx)
        else:
            cls = "iv-step-item"
            prefix = str(idx)
        parts.append(f'<span class="{cls}"><span>{prefix}</span><span>{html.escape(label)}</span></span>')
        if idx < len(steps):
            parts.append('<span class="iv-step-sep">→</span>')
    st.markdown(f'<div class="iv-stepper">{"".join(parts)}</div>', unsafe_allow_html=True)


def _initials(name: str) -> str:
    parts = [p for p in str(name or "C").strip().split() if p]
    if not parts:
        return "C"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def _handle_logout(api_request_fn, clear_auth_fn) -> None:
    api_request_fn("POST", "/api/v1/auth/logout", auth=True)
    clear_auth_fn()
    st.switch_page("app.py")


def render_navbar(active_page: str = "home", page_variant: str = "app") -> None:
    """Render the sticky horizontal top navigation bar (left brand, center links, right auth/profile).

    Uses Streamlit-native buttons with st.switch_page so Supabase session state is never lost.
    Includes a responsive hamburger popover menu on screens <= 1024px.
    """
    from utils import api_request, clear_auth_session, init_session_state, is_authenticated

    init_session_state()
    inject_theme(page_variant=page_variant)
    signed_in = is_authenticated()
    user = st.session_state.get("user") or {}
    display_name = str(user.get("display_name") or "Candidate")
    short_name = display_name if len(display_name) <= 16 else display_name[:14] + "…"
    email = str(user.get("email") or "")

    with st.container(key="iv_navbar", width="stretch"):
        with st.container(
            key="iv_nav_inner",
            width="stretch",
            horizontal=True,
            vertical_alignment="center",
            horizontal_alignment="distribute",
            wrap=False,
            gap="small",
        ):
            # Left: InterVue AI Logo & Name
            with st.container(key="iv_nav_brand", width="content"):
                if st.button("InterVue AI", key="iv_brand_btn", help="Go to InterVue AI Home", width="content"):
                    st.switch_page("app.py")

            # Center: Horizontal Navigation Links (desktop)
            with st.container(
                key="iv_nav_links",
                width="content",
                horizontal=True,
                vertical_alignment="center",
                horizontal_alignment="center",
                wrap=False,
                gap="small",
            ):
                for page_id, label, path, tooltip in NAV_ITEMS:
                    is_active = active_page == page_id
                    btn_key = f"iv_nav_item_active_{page_id}" if is_active else f"iv_nav_item_{page_id}"
                    if st.button(label, key=btn_key, help=tooltip, width="content"):
                        st.switch_page(path)

            # Right: Profile / Auth + Responsive Hamburger
            with st.container(
                key="iv_nav_right",
                width="content",
                horizontal=True,
                vertical_alignment="center",
                horizontal_alignment="right",
                wrap=False,
                gap="small",
            ):
                with st.container(
                    key="iv_nav_desktop_auth",
                    width="content",
                    horizontal=True,
                    vertical_alignment="center",
                    wrap=False,
                    gap="small",
                ):
                    if signed_in:
                        with st.popover(short_name, icon=":material/account_circle:", key="iv_nav_profile", width="content"):
                            render_html(
                                f"""
                                <div style="display:flex;align-items:center;gap:0.75rem;padding:0.25rem 0.1rem 0.75rem 0.1rem;border-bottom:1px solid rgba(148,163,184,0.14);margin-bottom:0.65rem;">
                                    <div class="iv-avatar-initials">{html.escape(_initials(display_name))}</div>
                                    <div style="min-width:0;">
                                        <div style="font-weight:700;color:#F8FAFC;font-size:0.92rem;">{html.escape(display_name)}</div>
                                        <div style="color:#94A3B8;font-size:0.78rem;overflow:hidden;text-overflow:ellipsis;">{html.escape(email)}</div>
                                    </div>
                                </div>
                                """
                            )
                            if st.button("Dashboard", icon=":material/dashboard:", key="iv_prof_dash", use_container_width=True):
                                st.switch_page("pages/3_Dashboard.py")
                            if st.button("New Interview", icon=":material/add_circle:", key="iv_prof_new", use_container_width=True):
                                st.switch_page("pages/4_Interview_Setup.py")
                            st.divider()
                            if st.button("Log Out", icon=":material/logout:", key="iv_prof_logout", use_container_width=True):
                                _handle_logout(api_request, clear_auth_session)

                        with st.container(key="iv_nav_logout_btn", width="content"):
                            if st.button("", icon=":material/logout:", key="iv_top_logout", help="Log Out", width="content"):
                                _handle_logout(api_request, clear_auth_session)
                    else:
                        login_key = "iv_nav_login_active" if active_page == "login" else "iv_nav_login"
                        signup_key = "iv_nav_signup_active" if active_page == "signup" else "iv_nav_signup"
                        with st.container(key=login_key, width="content"):
                            if st.button("Login", key=f"{login_key}_btn", help="Sign in to your account", width="content"):
                                st.switch_page("pages/1_Login.py")
                        with st.container(key=signup_key, width="content"):
                            if st.button("Sign Up", key=f"{signup_key}_btn", help="Create a candidate account", width="content"):
                                st.switch_page("pages/2_Sign_Up.py")

                # Mobile / Narrow-screen Hamburger Menu Popover
                with st.container(key="iv_nav_mobile", width="content"):
                    with st.popover("", icon=":material/menu:", key="iv_nav_hamburger", help="Navigation menu", width="content"):
                        st.markdown(
                            '<div style="font-weight:700;font-size:0.82rem;color:#94A3B8;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:0.4rem;">Navigation</div>',
                            unsafe_allow_html=True,
                        )
                        if st.button(
                            "Home",
                            icon=":material/home:",
                            key="iv_mob_home",
                            use_container_width=True,
                            type="primary" if active_page == "home" else "secondary",
                        ):
                            st.switch_page("app.py")
                        for page_id, label, path, _ in NAV_ITEMS:
                            if st.button(
                                label,
                                key=f"iv_mob_{page_id}",
                                use_container_width=True,
                                type="primary" if active_page == page_id else "secondary",
                            ):
                                st.switch_page(path)
                        st.divider()
                        if signed_in:
                            st.caption(f"Signed in as **{display_name}**")
                            if st.button("Log Out", icon=":material/logout:", key="iv_mob_logout", use_container_width=True):
                                _handle_logout(api_request, clear_auth_session)
                        else:
                            if st.button("Login", icon=":material/login:", key="iv_mob_login", use_container_width=True):
                                st.switch_page("pages/1_Login.py")
                            if st.button("Sign Up", type="primary", icon=":material/person_add:", key="iv_mob_signup", use_container_width=True):
                                st.switch_page("pages/2_Sign_Up.py")


def render_footer() -> None:
    """Minimal subtle SaaS footer."""
    render_html(
        '<div class="iv-footer-note">'
        'InterVue AI · AI-powered mock interview practice platform — strictly for coaching, not a hiring decision system.'
        '</div>'
    )


def build_score_trend_chart(scored_rows: list[dict[str, Any]]) -> alt.Chart:
    """Build a dark-themed Altair area/line chart of interview score trend."""
    df = pd.DataFrame(scored_rows)
    base = alt.Chart(df).encode(
        x=alt.X(
            "label:N",
            sort=None,
            axis=alt.Axis(
                title=None,
                labelColor="#94A3B8",
                labelAngle=-18,
                domainColor="#1E293B",
                tickColor="#1E293B",
                grid=False,
                labelFontSize=11,
            ),
        ),
        y=alt.Y(
            "score:Q",
            scale=alt.Scale(domain=[0, 100]),
            axis=alt.Axis(
                title="Score / 100",
                titleColor="#64748B",
                titleFontSize=11,
                labelColor="#94A3B8",
                gridColor="rgba(148, 163, 184, 0.10)",
                domainColor="transparent",
                tickColor="transparent",
            ),
        ),
        tooltip=[
            alt.Tooltip("role:N", title="Role"),
            alt.Tooltip("date:N", title="Date"),
            alt.Tooltip("score:Q", title="Score", format=".0f"),
            alt.Tooltip("grade:N", title="Grade"),
        ],
    )

    area = base.mark_area(
        interpolate="monotone",
        line=False,
        color=alt.Gradient(
            gradient="linear",
            stops=[
                alt.GradientStop(color="rgba(124, 92, 255, 0.36)", offset=0),
                alt.GradientStop(color="rgba(59, 130, 246, 0.02)", offset=1),
            ],
            x1=1,
            x2=1,
            y1=1,
            y2=0,
        ),
    )
    line = base.mark_line(interpolate="monotone", strokeWidth=2.5, color="#8B75FF")
    points = base.mark_circle(size=72, color="#FFFFFF", stroke="#7C5CFF", strokeWidth=2.5)

    return (
        (area + line + points)
        .properties(height=250)
        .configure(background="transparent")
        .configure_view(strokeWidth=0)
    )


def build_status_breakdown_chart(status_counts: dict[str, int]) -> alt.Chart:
    """Build a dark-themed Altair donut chart for interview session status."""
    palette = {
        "Completed": "#34D399",
        "In Progress": "#7C5CFF",
        "Ready": "#3B82F6",
        "Preparing": "#FBBF24",
        "Created": "#64748B",
        "Cancelled": "#475569",
        "Failed": "#F87171",
    }
    rows = [{"status": k, "count": v} for k, v in status_counts.items() if v > 0]
    df = pd.DataFrame(rows)
    domain = [r["status"] for r in rows]
    range_colors = [palette.get(s, "#64748B") for s in domain]

    return (
        alt.Chart(df)
        .mark_arc(innerRadius=54, outerRadius=88, cornerRadius=5, stroke="#0F1629", strokeWidth=2)
        .encode(
            theta=alt.Theta("count:Q", stack=True),
            color=alt.Color(
                "status:N",
                scale=alt.Scale(domain=domain, range=range_colors),
                legend=alt.Legend(
                    title=None,
                    labelColor="#CBD5E1",
                    labelFontSize=12,
                    orient="bottom",
                    columns=2,
                    symbolType="circle",
                ),
            ),
            tooltip=[
                alt.Tooltip("status:N", title="Status"),
                alt.Tooltip("count:Q", title="Sessions"),
            ],
        )
        .properties(height=250)
        .configure(background="transparent")
        .configure_view(strokeWidth=0)
    )


def build_category_bar_chart(category_scores: dict[str, Any]) -> alt.Chart | None:
    """Build a horizontal Altair bar chart of report category scores."""
    rows = []
    for key, entry in category_scores.items():
        if isinstance(entry, dict) and isinstance(entry.get("score"), (int, float)):
            weight = entry.get("weight")
            label = key.replace("_", " ").title()
            rows.append(
                {
                    "category": label,
                    "score": float(entry["score"]),
                    "weight": f"{int(weight * 100)}%" if isinstance(weight, (int, float)) else "—",
                }
            )
    if not rows:
        return None
    df = pd.DataFrame(rows)
    return (
        alt.Chart(df)
        .mark_bar(cornerRadiusEnd=6, height=22, color="#7C5CFF")
        .encode(
            x=alt.X(
                "score:Q",
                scale=alt.Scale(domain=[0, 100]),
                axis=alt.Axis(
                    title="Score / 100",
                    titleColor="#64748B",
                    labelColor="#94A3B8",
                    gridColor="rgba(148, 163, 184, 0.10)",
                    domainColor="transparent",
                ),
            ),
            y=alt.Y(
                "category:N",
                sort=None,
                axis=alt.Axis(title=None, labelColor="#E2E8F0", labelFontSize=12, tickColor="transparent", domainColor="transparent"),
            ),
            color=alt.Color(
                "score:Q",
                scale=alt.Scale(domain=[0, 50, 75, 100], range=["#F87171", "#FBBF24", "#60A5FA", "#34D399"]),
                legend=None,
            ),
            tooltip=[
                alt.Tooltip("category:N", title="Category"),
                alt.Tooltip("score:Q", title="Score", format=".0f"),
                alt.Tooltip("weight:N", title="Weight"),
            ],
        )
        .properties(height=max(180, len(rows) * 46))
        .configure(background="transparent")
        .configure_view(strokeWidth=0)
    )
