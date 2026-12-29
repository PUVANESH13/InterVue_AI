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

def _build_avatar_studio_html(embed_url: str, job_title: str) -> str:
    """Build a self-contained Beyond Presence studio with zero-reload fullscreen & zoom controls.

    Running fullscreen and zoom client-side inside the same wrapper document ensures:
    - Live WebRTC avatar voice, lip sync, and candidate PiP webcam never reload or disconnect.
    - Fullscreen hides Streamlit chrome/headers/margins and supports Escape-key exit.
    - Zoom scales only the avatar viewport (preserving aspect ratio) instead of the whole page.
    """
    safe_url = html.escape(str(embed_url), quote=True)
    safe_title = html.escape(str(job_title or "Live Interview"))
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<style>
  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}
  html, body {{
    width: 100%;
    height: 100%;
    overflow: hidden;
    background: transparent;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    color: #F1F5F9;
  }}
  .iv-stage {{
    display: flex;
    flex-direction: column;
    width: 100%;
    height: 100%;
    border: 1px solid rgba(124, 92, 255, 0.34);
    border-radius: 16px;
    overflow: hidden;
    background: #070B14;
    box-shadow: 0 18px 50px rgba(0, 0, 0, 0.45), 0 0 0 1px rgba(59, 130, 246, 0.08);
  }}
  /* Native Fullscreen API + Theater Fallback */
  .iv-stage:fullscreen,
  .iv-stage:-webkit-full-screen,
  .iv-stage.iv-theater-active {{
    width: 100vw !important;
    height: 100vh !important;
    border-radius: 0 !important;
    border: none !important;
    box-shadow: none !important;
    background: #050811 !important;
  }}
  .iv-stage.iv-theater-active {{
    position: fixed !important;
    inset: 0 !important;
    z-index: 999999 !important;
  }}
  .iv-toolbar {{
    flex: 0 0 48px;
    height: 48px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 0 12px;
    background: linear-gradient(180deg, rgba(15, 22, 41, 0.96) 0%, rgba(10, 14, 26, 0.94) 100%);
    border-bottom: 1px solid rgba(148, 163, 184, 0.14);
    user-select: none;
  }}
  .iv-stage-meta {{
    display: flex;
    align-items: center;
    gap: 8px;
    min-width: 0;
  }}
  .iv-live-dot {{
    width: 8px;
    height: 8px;
    border-radius: 999px;
    background: #34D399;
    box-shadow: 0 0 10px rgba(52, 211, 153, 0.85);
    flex-shrink: 0;
    animation: ivPulse 2s ease-in-out infinite;
  }}
  @keyframes ivPulse {{
    0%, 100% {{ opacity: 1; transform: scale(1); }}
    50% {{ opacity: 0.55; transform: scale(0.9); }}
  }}
  .iv-stage-label {{
    font-size: 12.5px;
    font-weight: 600;
    color: #E2E8F0;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .iv-controls {{
    display: flex;
    align-items: center;
    gap: 8px;
    flex-shrink: 0;
  }}
  .iv-zoom-group {{
    display: inline-flex;
    align-items: center;
    gap: 2px;
    padding: 3px;
    border-radius: 10px;
    background: rgba(8, 12, 23, 0.85);
    border: 1px solid rgba(148, 163, 184, 0.18);
  }}
  .iv-btn {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    height: 30px;
    padding: 0 8px;
    border-radius: 8px;
    border: 1px solid transparent;
    background: transparent;
    color: #CBD5E1;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
    transition: background 0.16s ease, color 0.16s ease, border-color 0.16s ease, transform 0.14s ease, box-shadow 0.16s ease;
  }}
  .iv-btn:hover:not(:disabled) {{
    background: rgba(124, 92, 255, 0.18);
    color: #FFFFFF;
    border-color: rgba(124, 92, 255, 0.42);
  }}
  .iv-btn:active:not(:disabled) {{
    transform: scale(0.96);
  }}
  .iv-btn:focus-visible {{
    outline: 2px solid #7C5CFF;
    outline-offset: 1px;
  }}
  .iv-btn:disabled {{
    opacity: 0.36;
    cursor: not-allowed;
  }}
  .iv-icon-btn {{
    width: 30px;
    padding: 0;
  }}
  .iv-zoom-readout {{
    min-width: 44px;
    text-align: center;
    font-size: 11.5px;
    font-weight: 700;
    color: #C4B5FD;
    letter-spacing: 0.01em;
    font-variant-numeric: tabular-nums;
  }}
  .iv-fs-btn {{
    height: 34px;
    padding: 0 12px;
    border-radius: 10px;
    background: linear-gradient(135deg, #7C5CFF 0%, #3B82F6 100%);
    border: 1px solid rgba(255, 255, 255, 0.16);
    color: #FFFFFF;
    box-shadow: 0 4px 14px rgba(124, 92, 255, 0.34);
  }}
  .iv-fs-btn:hover:not(:disabled) {{
    background: linear-gradient(135deg, #8B6EFF 0%, #4B91FF 100%);
    border-color: rgba(255, 255, 255, 0.28);
    box-shadow: 0 6px 20px rgba(124, 92, 255, 0.48);
    transform: translateY(-1px);
  }}
  .iv-fs-btn.is-exit {{
    background: rgba(239, 68, 68, 0.18);
    border-color: rgba(248, 113, 113, 0.48);
    color: #FEE2E2;
    box-shadow: 0 4px 14px rgba(239, 68, 68, 0.18);
  }}
  .iv-fs-btn.is-exit:hover:not(:disabled) {{
    background: rgba(239, 68, 68, 0.30);
    border-color: rgba(248, 113, 113, 0.72);
    color: #FFFFFF;
  }}
  .iv-viewport-shell {{
    position: relative;
    flex: 1 1 auto;
    min-height: 0;
    width: 100%;
    height: calc(100% - 48px);
    overflow: hidden;
  }}
  .iv-viewport {{
    position: relative;
    width: 100%;
    height: 100%;
    display: flex;
    overflow: hidden;
    background: radial-gradient(circle at center, #0E1529 0%, #060913 100%);
    scrollbar-width: thin;
    scrollbar-color: rgba(124, 92, 255, 0.45) rgba(8, 12, 23, 0.6);
  }}
  .iv-fs-corner {{
    position: absolute;
    top: 12px;
    right: 12px;
    z-index: 40;
    width: 40px;
    height: 40px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    border-radius: 11px;
    background: rgba(10, 14, 26, 0.78);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid rgba(124, 92, 255, 0.52);
    color: #F8FAFC;
    cursor: pointer;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45), 0 0 0 1px rgba(59, 130, 246, 0.14);
    transition: background 0.18s ease, border-color 0.18s ease, transform 0.16s ease, box-shadow 0.18s ease, right 0.16s ease;
  }}
  .iv-fs-corner:hover {{
    background: linear-gradient(135deg, #7C5CFF 0%, #3B82F6 100%);
    border-color: rgba(255, 255, 255, 0.35);
    box-shadow: 0 10px 28px rgba(124, 92, 255, 0.52);
    transform: translateY(-1px) scale(1.04);
  }}
  .iv-fs-corner:active {{
    transform: scale(0.96);
  }}
  .iv-fs-corner:focus-visible {{
    outline: 2px solid #A78BFA;
    outline-offset: 2px;
  }}
  .iv-fs-corner.is-exit {{
    background: rgba(24, 15, 24, 0.84);
    border-color: rgba(248, 113, 113, 0.62);
    color: #FEE2E2;
  }}
  .iv-fs-corner.is-exit:hover {{
    background: rgba(239, 68, 68, 0.88);
    border-color: rgba(254, 202, 202, 0.55);
    color: #FFFFFF;
    box-shadow: 0 10px 26px rgba(239, 68, 68, 0.42);
  }}
  .iv-viewport-shell.has-scrollbar .iv-fs-corner {{
    right: 18px;
  }}
  .iv-viewport.is-zoomed {{
    overflow: auto;
  }}
  .iv-viewport::-webkit-scrollbar {{
    width: 7px;
    height: 7px;
  }}
  .iv-viewport::-webkit-scrollbar-track {{
    background: rgba(8, 12, 23, 0.65);
  }}
  .iv-viewport::-webkit-scrollbar-thumb {{
    background: rgba(124, 92, 255, 0.45);
    border-radius: 999px;
  }}
  .iv-zoom-layer {{
    position: relative;
    flex: 0 0 auto;
    width: 100%;
    height: 100%;
    margin: auto;
    transition: width 0.26s cubic-bezier(0.22, 1, 0.36, 1), height 0.26s cubic-bezier(0.22, 1, 0.36, 1);
  }}
  .iv-zoom-layer iframe {{
    display: block;
    width: 100%;
    height: 100%;
    border: none;
    background: #070B14;
  }}
  .iv-fs-hint {{
    display: none;
    font-size: 11px;
    color: #94A3B8;
    background: rgba(8, 12, 23, 0.72);
    border: 1px solid rgba(148, 163, 184, 0.16);
    border-radius: 6px;
    padding: 2px 7px;
    white-space: nowrap;
  }}
  .iv-stage:fullscreen .iv-fs-hint,
  .iv-stage:-webkit-full-screen .iv-fs-hint,
  .iv-stage.iv-theater-active .iv-fs-hint {{
    display: inline-flex;
    align-items: center;
  }}
  @media (max-width: 600px) {{
    .iv-stage-label,
    .iv-fs-hint,
    .iv-fs-text {{
      display: none !important;
    }}
    .iv-fs-btn {{
      padding: 0 9px;
    }}
    .iv-toolbar {{
      padding: 0 8px;
    }}
  }}
</style>
</head>
<body>
  <div id="iv-studio-stage" class="iv-stage">
    <div class="iv-toolbar">
      <div class="iv-stage-meta">
        <span class="iv-live-dot" aria-hidden="true"></span>
        <span class="iv-stage-label" title="{safe_title}">{safe_title}</span>
        <span class="iv-fs-hint">Press Esc to exit</span>
      </div>
      <div class="iv-controls">
        <div class="iv-zoom-group" role="group" aria-label="Avatar zoom controls">
          <button id="iv-zoom-out" class="iv-btn iv-icon-btn" type="button" title="Zoom out" aria-label="Zoom out">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><line x1="5" y1="12" x2="19" y2="12"/></svg>
          </button>
          <span id="iv-zoom-label" class="iv-zoom-readout" aria-live="polite">100%</span>
          <button id="iv-zoom-in" class="iv-btn iv-icon-btn" type="button" title="Zoom in" aria-label="Zoom in">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
          </button>
          <button id="iv-zoom-reset" class="iv-btn iv-icon-btn" type="button" title="Reset zoom (100%)" aria-label="Reset zoom">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><polyline points="3 3 3 8 8 8"/></svg>
          </button>
        </div>
        <button id="iv-fs-toggle" class="iv-btn iv-fs-btn" type="button" title="Enter fullscreen" aria-label="Toggle fullscreen">
          <svg id="iv-fs-icon" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
            <polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/>
            <line x1="21" y1="3" x2="14" y2="10"/><line x1="3" y1="21" x2="10" y2="14"/>
          </svg>
          <span id="iv-fs-text" class="iv-fs-text">Fullscreen</span>
        </button>
      </div>
    </div>
    <div id="iv-viewport-shell" class="iv-viewport-shell">
      <button id="iv-fs-corner-btn" class="iv-fs-corner" type="button" title="Enter fullscreen" aria-label="Enter fullscreen">
        <svg id="iv-fs-corner-icon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
          <polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/>
          <line x1="21" y1="3" x2="14" y2="10"/><line x1="3" y1="21" x2="10" y2="14"/>
        </svg>
      </button>
      <div id="iv-viewport" class="iv-viewport">
        <div id="iv-zoom-layer" class="iv-zoom-layer">
          <iframe
            id="iv-bey-iframe"
            src="{safe_url}"
            allow="camera; microphone; fullscreen; autoplay; display-capture"
            allowfullscreen
            frameborder="0"
            title="Beyond Presence 3D AI Interviewer"
          ></iframe>
        </div>
      </div>
    </div>
  </div>
<script>
  (function () {{
    var ZOOM_STEPS = [75, 100, 125, 150, 175, 200];
    var DEFAULT_INDEX = 1; // 100%
    var zoomIndex = DEFAULT_INDEX;
    var theaterActive = false;
    var prevParentStyles = null;

    var stage = document.getElementById("iv-studio-stage");
    var viewportShell = document.getElementById("iv-viewport-shell");
    var viewport = document.getElementById("iv-viewport");
    var zoomLayer = document.getElementById("iv-zoom-layer");
    var zoomLabel = document.getElementById("iv-zoom-label");
    var zoomOutBtn = document.getElementById("iv-zoom-out");
    var zoomInBtn = document.getElementById("iv-zoom-in");
    var zoomResetBtn = document.getElementById("iv-zoom-reset");
    var fsBtn = document.getElementById("iv-fs-toggle");
    var fsText = document.getElementById("iv-fs-text");
    var fsIcon = document.getElementById("iv-fs-icon");
    var fsCornerBtn = document.getElementById("iv-fs-corner-btn");
    var fsCornerIcon = document.getElementById("iv-fs-corner-icon");

    var EXPAND_SVG = '<polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" y1="3" x2="14" y2="10"/><line x1="3" y1="21" x2="10" y2="14"/>';
    var COMPRESS_SVG = '<polyline points="4 14 10 14 10 20"/><polyline points="20 10 14 10 14 4"/><line x1="14" y1="10" x2="21" y2="3"/><line x1="3" y1="21" x2="10" y2="14"/>';

    function centerViewport() {{
      requestAnimationFrame(function () {{
        if (viewport.scrollWidth > viewport.clientWidth) {{
          viewport.scrollLeft = (viewport.scrollWidth - viewport.clientWidth) / 2;
        }} else {{
          viewport.scrollLeft = 0;
        }}
        if (viewport.scrollHeight > viewport.clientHeight) {{
          viewport.scrollTop = (viewport.scrollHeight - viewport.clientHeight) / 2;
        }} else {{
          viewport.scrollTop = 0;
        }}
      }});
    }}

    function applyZoom() {{
      var pct = ZOOM_STEPS[zoomIndex];
      zoomLayer.style.width = pct + "%";
      zoomLayer.style.height = pct + "%";
      zoomLabel.textContent = pct + "%";
      viewport.classList.toggle("is-zoomed", pct > 100);
      viewportShell.classList.toggle("has-scrollbar", pct > 100);
      zoomOutBtn.disabled = zoomIndex <= 0;
      zoomInBtn.disabled = zoomIndex >= ZOOM_STEPS.length - 1;
      zoomResetBtn.disabled = zoomIndex === DEFAULT_INDEX;
      if (pct > 100) {{
        setTimeout(centerViewport, 280);
      }} else {{
        viewport.scrollLeft = 0;
        viewport.scrollTop = 0;
      }}
    }}

    function isNativeFullscreen() {{
      return document.fullscreenElement === stage || document.webkitFullscreenElement === stage;
    }}

    function updateFsButton() {{
      var active = isNativeFullscreen() || theaterActive;
      fsBtn.classList.toggle("is-exit", active);
      fsText.textContent = active ? "Exit Fullscreen" : "Fullscreen";
      fsBtn.title = active ? "Exit fullscreen (Esc)" : "Enter fullscreen";
      fsBtn.setAttribute("aria-label", active ? "Exit fullscreen" : "Enter fullscreen");
      fsIcon.innerHTML = active ? COMPRESS_SVG : EXPAND_SVG;
      fsCornerBtn.classList.toggle("is-exit", active);
      fsCornerBtn.title = active ? "Exit fullscreen (Esc)" : "Enter fullscreen";
      fsCornerBtn.setAttribute("aria-label", active ? "Exit fullscreen" : "Enter fullscreen");
      fsCornerIcon.innerHTML = active ? COMPRESS_SVG : EXPAND_SVG;
      if (ZOOM_STEPS[zoomIndex] > 100) {{
        setTimeout(centerViewport, 120);
      }}
    }}

    function setParentTheater(enable) {{
      theaterActive = enable;
      stage.classList.toggle("iv-theater-active", enable);
      try {{
        var frameEl = window.frameElement;
        var pDoc = window.parent && window.parent.document;
        if (frameEl && pDoc) {{
          if (enable) {{
            prevParentStyles = {{
              position: frameEl.style.position,
              top: frameEl.style.top,
              left: frameEl.style.left,
              width: frameEl.style.width,
              height: frameEl.style.height,
              zIndex: frameEl.style.zIndex,
              borderRadius: frameEl.style.borderRadius,
              overflow: pDoc.body.style.overflow,
            }};
            frameEl.style.position = "fixed";
            frameEl.style.top = "0";
            frameEl.style.left = "0";
            frameEl.style.width = "100vw";
            frameEl.style.height = "100vh";
            frameEl.style.zIndex = "999999";
            frameEl.style.borderRadius = "0";
            pDoc.body.style.overflow = "hidden";
            var nav = pDoc.querySelector(".st-key-iv_navbar");
            if (nav) nav.style.display = "none";
          }} else if (prevParentStyles) {{
            frameEl.style.position = prevParentStyles.position;
            frameEl.style.top = prevParentStyles.top;
            frameEl.style.left = prevParentStyles.left;
            frameEl.style.width = prevParentStyles.width;
            frameEl.style.height = prevParentStyles.height;
            frameEl.style.zIndex = prevParentStyles.zIndex;
            frameEl.style.borderRadius = prevParentStyles.borderRadius;
            pDoc.body.style.overflow = prevParentStyles.overflow;
            var navRestore = pDoc.querySelector(".st-key-iv_navbar");
            if (navRestore) navRestore.style.display = "";
            prevParentStyles = null;
          }}
        }}
      }} catch (err) {{
        // Cross-origin restriction: inner theater mode remains active inside frame
      }}
      updateFsButton();
    }}

    function toggleFullscreen() {{
      if (isNativeFullscreen()) {{
        if (document.exitFullscreen) {{
          document.exitFullscreen().catch(function () {{}});
        }} else if (document.webkitExitFullscreen) {{
          document.webkitExitFullscreen();
        }}
        return;
      }}
      if (theaterActive) {{
        setParentTheater(false);
        return;
      }}
      var req = stage.requestFullscreen || stage.webkitRequestFullscreen;
      if (req) {{
        try {{
          var p = req.call(stage);
          if (p && typeof p.catch === "function") {{
            p.catch(function () {{
              setParentTheater(true);
            }});
          }}
        }} catch (err) {{
          setParentTheater(true);
        }}
      }} else {{
        setParentTheater(true);
      }}
    }}

    zoomOutBtn.addEventListener("click", function () {{
      if (zoomIndex > 0) {{
        zoomIndex -= 1;
        applyZoom();
      }}
    }});
    zoomInBtn.addEventListener("click", function () {{
      if (zoomIndex < ZOOM_STEPS.length - 1) {{
        zoomIndex += 1;
        applyZoom();
      }}
    }});
    zoomResetBtn.addEventListener("click", function () {{
      zoomIndex = DEFAULT_INDEX;
      applyZoom();
    }});
    fsBtn.addEventListener("click", toggleFullscreen);
    fsCornerBtn.addEventListener("click", toggleFullscreen);

    document.addEventListener("fullscreenchange", updateFsButton);
    document.addEventListener("webkitfullscreenchange", updateFsButton);

    function onKeyDown(e) {{
      if (e.key === "Escape" && theaterActive && !isNativeFullscreen()) {{
        setParentTheater(false);
      }}
    }}
    document.addEventListener("keydown", onKeyDown);
    try {{
      if (window.parent && window.parent.document) {{
        window.parent.document.addEventListener("keydown", onKeyDown);
      }}
    }} catch (err) {{}}

    window.addEventListener("resize", function () {{
      if (ZOOM_STEPS[zoomIndex] > 100) {{
        centerViewport();
      }}
    }});

    applyZoom();
    updateFsButton();
  }})();
</script>
</body>
</html>"""


left, right = st.columns([3, 2], gap="large")

with left:
    st.markdown("#### Live Beyond Presence 3D Avatar")
    st.caption(
        "Use the studio bar above the video to zoom (75%–200%) or enter fullscreen (press Esc to exit). "
        "Voice output, lip sync, and your webcam preview stream directly from Beyond Presence."
    )
    components.html(
        _build_avatar_studio_html(embed_url, session["job_title"]),
        height=580,
        scrolling=False,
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
