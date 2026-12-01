"""3D visual layer for the Streamlit app (pure CSS 3D transforms, no JS)."""
from __future__ import annotations

import streamlit as st

_CSS = """
<style>
/* ---------- page backdrop: soft depth glow ---------- */
.stApp {
  background:
    radial-gradient(900px 500px at 15% -10%, rgba(124,92,255,.28), transparent 60%),
    radial-gradient(800px 500px at 100% 10%, rgba(0,200,255,.18), transparent 60%),
    #0b0d1a;
}

/* ---------- hero with rotating 3D cube ---------- */
.hero3d { display:flex; align-items:center; gap:56px; padding:8px 4px 20px; flex-wrap:wrap; }
.hero3d .copy { flex:1; min-width:260px; }
.hero3d h1 { margin:0 0 6px; font-size:2.4rem; letter-spacing:-.02em;
  background:linear-gradient(90deg,#fff,#b9a8ff 60%,#6fe0ff); -webkit-background-clip:text;
  background-clip:text; color:transparent; }
.hero3d p { margin:0; opacity:.75; }
.scene3d { width:120px; height:120px; perspective:600px; margin:20px 30px; flex:none; }
.cube3d { position:relative; width:100%; height:100%; transform-style:preserve-3d;
  animation:spin3d 14s linear infinite; }
.cube3d .face { position:absolute; inset:0; display:flex; align-items:center; justify-content:center;
  font-size:2.2rem; border:1px solid rgba(255,255,255,.28); border-radius:14px;
  background:linear-gradient(135deg,rgba(124,92,255,.55),rgba(0,200,255,.35));
  box-shadow:inset 0 0 30px rgba(255,255,255,.12); backdrop-filter:blur(2px); }
.cube3d .f1 { transform:rotateY(0deg)   translateZ(60px); }
.cube3d .f2 { transform:rotateY(90deg)  translateZ(60px); }
.cube3d .f3 { transform:rotateY(180deg) translateZ(60px); }
.cube3d .f4 { transform:rotateY(-90deg) translateZ(60px); }
.cube3d .f5 { transform:rotateX(90deg)  translateZ(60px); }
.cube3d .f6 { transform:rotateX(-90deg) translateZ(60px); }
@keyframes spin3d { from { transform:rotateX(-20deg) rotateY(0deg); }
                    to   { transform:rotateX(-20deg) rotateY(360deg); } }

/* ---------- tilt-on-hover 3D cards (agent panels) ---------- */
.st-key-agent_Research_Agent, .st-key-agent_Writer_Agent,
.st-key-agent_SEO_Agent, .st-key-agent_Reviewer_Agent {
  perspective:1200px;
}
.st-key-agent_Research_Agent > div, .st-key-agent_Writer_Agent > div,
.st-key-agent_SEO_Agent > div, .st-key-agent_Reviewer_Agent > div {
  transform:rotateX(0) rotateY(0) translateZ(0);
  transition:transform .35s ease, box-shadow .35s ease;
  border-radius:16px;
  box-shadow:0 10px 24px rgba(0,0,0,.35), 0 2px 0 rgba(255,255,255,.05) inset;
}
.st-key-agent_Research_Agent:hover > div, .st-key-agent_Writer_Agent:hover > div,
.st-key-agent_SEO_Agent:hover > div, .st-key-agent_Reviewer_Agent:hover > div {
  transform:rotateX(2.5deg) rotateY(-3deg) translateZ(14px);
  box-shadow:-14px 22px 40px rgba(0,0,0,.5), 0 0 28px rgba(124,92,255,.25);
}
.st-key-agent_Research_Agent [data-testid="stExpander"], .st-key-agent_Writer_Agent [data-testid="stExpander"],
.st-key-agent_SEO_Agent [data-testid="stExpander"], .st-key-agent_Reviewer_Agent [data-testid="stExpander"] {
  border:1px solid rgba(255,255,255,.10); border-radius:16px;
  background:linear-gradient(160deg,rgba(255,255,255,.06),rgba(255,255,255,.01));
}

/* ---------- chunky 3D "pressable" generate button ---------- */
.st-key-generate button {
  background:linear-gradient(180deg,#9078ff,#6a45f5); color:#fff; font-weight:700;
  border:none; border-radius:14px; padding:.65rem 1.6rem;
  box-shadow:0 6px 0 #4527c4, 0 14px 26px rgba(106,69,245,.45);
  transform:translateY(0); transition:transform .12s ease, box-shadow .12s ease;
}
.st-key-generate button:hover { transform:translateY(-2px);
  box-shadow:0 8px 0 #4527c4, 0 18px 30px rgba(106,69,245,.55); }
.st-key-generate button:active { transform:translateY(5px);
  box-shadow:0 1px 0 #4527c4, 0 4px 10px rgba(106,69,245,.4); }

/* ---------- raised sidebar + final result panel ---------- */
section[data-testid="stSidebar"] { box-shadow:6px 0 30px rgba(0,0,0,.45); }
.st-key-final_panel { padding:1rem 1.2rem; border-radius:18px;
  border:1px solid rgba(255,255,255,.10);
  background:linear-gradient(160deg,rgba(124,92,255,.14),rgba(0,200,255,.05));
  box-shadow:0 18px 40px rgba(0,0,0,.45), 0 0 0 1px rgba(255,255,255,.03) inset; }

@media (prefers-reduced-motion: reduce) { .cube3d { animation:none; } }
</style>
"""

_HERO = """
<div class="hero3d">
  <div class="scene3d" aria-hidden="true">
    <div class="cube3d">
      <div class="face f1">🔎</div><div class="face f2">✍️</div>
      <div class="face f3">📈</div><div class="face f4">🧐</div>
      <div class="face f5">📝</div><div class="face f6">🚀</div>
    </div>
  </div>
  <div class="copy">
    <h1>AI SEO Content Team</h1>
    <p>Research → Write → SEO optimize → Review, powered by AutoGen agents.</p>
  </div>
</div>
"""


def inject_3d_styles() -> None:
    st.html(_CSS)


def render_hero() -> None:
    st.html(_HERO)
