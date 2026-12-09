"""Visual language of the Investify platform.

Palette: warm off-white paper, deep navy ink, teal accent, five status colours
(blue, green, amber, red, purple) each with a pastel wash. All HTML builders
escape their text; nothing here reads evidence or model outputs.
"""
from html import escape

import streamlit as st

FONT = '"Inter", "Source Sans", "Segoe UI", system-ui, -apple-system, sans-serif'
PAPER    = '#F7F8FA'
SURFACE  = '#FFFFFF'
INK      = '#0F1C2E'
INK_SOFT = '#3D4F63'
MUTED    = '#6B7A8D'
LINE     = '#E2E8F0'
ACCENT   = '#0E7C86'          # teal — interactive primary
ACCENT_DARK = '#0A5F68'

# Five semantic colours — strong + wash
BLUE,   BLUE_WASH   = '#2563EB', '#EFF6FF'
GREEN,  GREEN_WASH  = '#16A34A', '#F0FDF4'
AMBER,  AMBER_WASH  = '#D97706', '#FFFBEB'
RED,    RED_WASH    = '#DC2626', '#FEF2F2'
PURPLE, PURPLE_WASH = '#7C3AED', '#F5F3FF'

# Decision chips
CHIPS = {
    'Observe': (BLUE_WASH,   '#1D4ED8', BLUE),
    'Buy':     (GREEN_WASH,  '#15803D', GREEN),
    'Hold':    (AMBER_WASH,  '#92400E', AMBER),
    'Sell':    (RED_WASH,    '#991B1B', RED),
    'good':    (GREEN_WASH,  '#15803D', GREEN),
    'bad':     (RED_WASH,    '#991B1B', RED),
    'neutral': (PURPLE_WASH, '#5B21B6', PURPLE),
    'info':    (BLUE_WASH,   '#1D4ED8', BLUE),
}
CHIP_ICONS = {'good': '&#10003;', 'bad': '&#10005;', 'neutral': '&#9675;'}

CSS = f"""
/* ── Investify Platform Design System ───────────────────────────────────── */
:root {{
  --inv-paper:{PAPER}; --inv-surface:{SURFACE}; --inv-ink:{INK}; --inv-ink-soft:{INK_SOFT};
  --inv-muted:{MUTED}; --inv-line:{LINE}; --inv-accent:{ACCENT}; --inv-accent-dark:{ACCENT_DARK};
  --inv-blue:{BLUE}; --inv-blue-wash:{BLUE_WASH};
  --inv-green:{GREEN}; --inv-green-wash:{GREEN_WASH};
  --inv-amber:{AMBER}; --inv-amber-wash:{AMBER_WASH};
  --inv-red:{RED}; --inv-red-wash:{RED_WASH};
  --inv-purple:{PURPLE}; --inv-purple-wash:{PURPLE_WASH};
  --inv-radius:12px; --inv-radius-lg:16px;
  --inv-shadow:0 1px 3px rgba(15,28,46,.06), 0 4px 16px rgba(15,28,46,.07);
  --inv-shadow-lg:0 2px 8px rgba(15,28,46,.08), 0 12px 32px rgba(15,28,46,.10);
  --inv-ease:cubic-bezier(.22,.68,0,1.2);
}}

/* ── Base ──────────────────────────────────────────────────────────────── */
.stApp {{ background:var(--inv-paper); color:var(--inv-ink); margin-top:0; padding-top:0; }}
.stApp, .stApp p, .stApp li, .stApp label,
.stApp button, .stApp input, .stApp textarea {{ font-family:{FONT}; }}
[data-testid="stHeader"],
[data-testid="stHeader"] > * {{
  background:transparent !important;
  border:none !important;
  box-shadow:none !important;
  backdrop-filter:none !important;
  -webkit-backdrop-filter:none !important;
}}
[data-testid="stDecoration"] {{ display:none !important; }}
[data-testid="stToolbar"] {{ visibility:hidden !important; }}
header[data-testid="stHeader"] {{ height:0 !important; min-height:0 !important; padding:0 !important; overflow:hidden !important; }}
.stApp > header {{ display:none !important; }}
.stApp {{ margin-top:0 !important; padding-top:0 !important; }}
section.main {{ padding-top:0 !important; }}
section.main > div:first-child {{ padding-top:0 !important; }}
div[data-testid="stAppViewContainer"] {{ padding-top:0 !important; }}
div[data-testid="stAppViewContainer"] > section {{ padding-top:0 !important; }}
div[data-testid="stMain"] {{ padding-top:0 !important; }}
[data-testid="stDecoration"], [data-testid="stToolbar"] {{ visibility:hidden; }}
.block-container {{ max-width:1180px; padding-top:1rem; padding-bottom:3rem; }}
@media (max-width:640px) {{ .block-container {{ padding-left:1rem; padding-right:1rem; padding-top:1.5rem; }} }}
h1,h2,h3,h4 {{ color:var(--inv-ink); font-family:{FONT}; letter-spacing:-.018em; }}
h1 {{ font-size:clamp(1.75rem,3vw,2.4rem) !important; font-weight:800 !important; line-height:1.15 !important; }}
h2 {{ font-size:1.5rem !important; font-weight:700 !important; }}
h3 {{ font-size:1.08rem !important; font-weight:700 !important; }}
.stApp p, .stApp li {{ line-height:1.65; }}
[data-testid="stCaptionContainer"], .stCaption {{ color:var(--inv-muted); font-size:.82rem; }}
hr {{ border-color:var(--inv-line) !important; }}

/* ── Animations ────────────────────────────────────────────────────────── */
@keyframes inv-rise {{ from {{ opacity:0; transform:translateY(12px); }} to {{ opacity:1; transform:none; }} }}
@keyframes inv-fade {{ from {{ opacity:0; }} to {{ opacity:1; }} }}
@keyframes inv-grow {{ from {{ transform:scaleX(0); }} }}
@keyframes inv-pop  {{ 0% {{ opacity:0; transform:scale(.55); }} 72% {{ transform:scale(1.07); }} 100% {{ opacity:1; transform:none; }} }}
.inv-rise {{ animation:inv-rise .45s var(--inv-ease) both; }}
[class*="st-key-inv_card"], [data-testid="stVegaLiteChart"] {{ animation:inv-rise .45s var(--inv-ease) both; }}
[data-testid="stAlert"], [data-testid="stMetric"] {{ animation:inv-fade .4s ease-out both; }}
@media (prefers-reduced-motion:reduce) {{
  .stApp *, .stApp *::before, .stApp *::after {{ animation:none !important; transition:none !important; }}
}}

/* ── Platform Header ───────────────────────────────────────────────────── */
.inv-platform-header {{
  display:flex; align-items:center; justify-content:space-between; gap:1rem; flex-wrap:wrap;
  padding:.5rem 0 1.1rem; border-bottom:2px solid var(--inv-line); margin-bottom:1rem;
  animation:inv-fade .5s ease-out both;
}}
.inv-brand {{ display:flex; align-items:center; gap:.85rem; }}
.inv-logo {{
  display:inline-flex; width:42px; height:42px; border-radius:11px;
  background:linear-gradient(135deg, {INK} 0%, #1a3350 100%);
  align-items:center; justify-content:center; box-shadow:var(--inv-shadow); flex:none;
}}
.inv-wordmark {{ font-size:1.5rem; font-weight:900; letter-spacing:.05em; color:var(--inv-ink); line-height:1; }}
.inv-platform-desc {{ font-size:.82rem; color:var(--inv-muted); margin-top:.18rem; letter-spacing:.01em; }}
.inv-header-right {{ display:flex; align-items:center; gap:.6rem; flex-wrap:wrap; }}
.inv-disclaimer-badge {{
  display:inline-flex; align-items:center; gap:.45rem;
  padding:.3rem .8rem; border-radius:999px;
  background:#FEF9EE; border:1px solid #F5D77A;
  font-size:.78rem; font-weight:600; color:#92400E;
  white-space:nowrap;
}}
.inv-disclaimer-badge::before {{ content:"⚠"; font-size:.85rem; }}

/* ── Navigation tabs ───────────────────────────────────────────────────── */
.st-key-ui_page [data-testid="stButtonGroup"] > div {{ gap:.4rem; }}
.st-key-ui_page button[data-variant="segmented_control"] {{
  min-height:2.5rem; height:auto; white-space:normal; border-radius:9px !important;
  font-weight:650; font-size:.9rem;
  transition:background-color .2s ease, color .2s ease, box-shadow .2s ease;
  border:1px solid transparent !important;
}}
.st-key-ui_page button[data-variant="segmented_control"]:hover {{
  background:rgba(14,124,134,.07) !important;
}}
.st-key-ui_page button[data-selected="true"] {{
  background:var(--inv-ink) !important; color:#fff !important;
  border-color:var(--inv-ink) !important; box-shadow:0 2px 10px rgba(15,28,46,.20);
}}
.st-key-ui_page button[data-selected="true"] p {{ color:#fff !important; }}

/* ── Hero Section ──────────────────────────────────────────────────────── */
.inv-hero {{
  background:linear-gradient(135deg, {INK} 0%, #162d4a 55%, #0f3a4a 100%);
  border-radius:var(--inv-radius-lg); padding:3rem 2.5rem 2.8rem;
  margin-bottom:2rem; position:relative; overflow:hidden;
  animation:inv-rise .55s var(--inv-ease) both;
}}
.inv-hero::before {{
  content:""; position:absolute; inset:0;
  background:radial-gradient(ellipse at 80% 50%, rgba(14,124,134,.35) 0%, transparent 70%);
  pointer-events:none;
}}
.inv-hero-eyebrow {{
  font-size:.78rem; font-weight:700; text-transform:uppercase; letter-spacing:.18em;
  color:{ACCENT}; margin-bottom:.6rem;
}}
.inv-hero h1 {{
  font-size:clamp(1.9rem,3.5vw,2.8rem) !important; font-weight:900 !important;
  color:#fff !important; line-height:1.12 !important; margin-bottom:.85rem;
}}
.inv-hero-sub {{
  font-size:1.05rem; color:rgba(255,255,255,.75); max-width:620px;
  line-height:1.65; margin-bottom:1.8rem;
}}
.inv-hero-cta {{
  display:flex; gap:.85rem; flex-wrap:wrap; align-items:center;
}}
.inv-hero-cta-primary {{
  display:inline-flex; align-items:center; gap:.5rem;
  background:{ACCENT}; color:#fff; border:none; border-radius:10px;
  padding:.75rem 1.6rem; font-size:1rem; font-weight:700; cursor:pointer;
  box-shadow:0 4px 16px rgba(14,124,134,.4);
  transition:background .2s ease, transform .15s ease;
  text-decoration:none;
}}
.inv-hero-cta-primary:hover {{ background:var(--inv-accent-dark); transform:translateY(-1px); }}
.inv-hero-cta-secondary {{
  display:inline-flex; align-items:center; gap:.5rem;
  background:rgba(255,255,255,.1); color:rgba(255,255,255,.9);
  border:1px solid rgba(255,255,255,.25); border-radius:10px;
  padding:.75rem 1.4rem; font-size:.95rem; font-weight:600; cursor:pointer;
  transition:background .2s ease;
}}
.inv-hero-cta-secondary:hover {{ background:rgba(255,255,255,.18); }}

/* ── Journey steps (3-stage) ───────────────────────────────────────────── */
.inv-journey {{
  display:grid; grid-template-columns:repeat(auto-fit, minmax(200px,1fr));
  gap:1rem; margin:1.5rem 0 .5rem;
}}
.inv-journey-step {{
  background:var(--inv-surface); border:1px solid var(--inv-line);
  border-radius:var(--inv-radius); padding:1.1rem 1.15rem;
  box-shadow:var(--inv-shadow); position:relative;
  animation:inv-rise .5s var(--inv-ease) both;
}}
.inv-journey-step:nth-child(2) {{ animation-delay:.08s; }}
.inv-journey-step:nth-child(3) {{ animation-delay:.16s; }}
.inv-journey-num {{
  display:inline-flex; width:2rem; height:2rem; border-radius:50%;
  background:var(--inv-ink); color:#fff;
  align-items:center; justify-content:center;
  font-size:.85rem; font-weight:800; margin-bottom:.6rem;
}}
.inv-journey-title {{ font-weight:700; color:var(--inv-ink); font-size:.95rem; margin-bottom:.3rem; }}
.inv-journey-text {{ font-size:.88rem; color:var(--inv-ink-soft); line-height:1.55; }}

/* ── Analysis Progress Stepper ─────────────────────────────────────────── */
.st-key-ui_step {{ width:100% !important; }}
.st-key-ui_step [data-testid="stRadioGroup"] {{
  display:flex; flex-wrap:nowrap; gap:0; width:100%; position:relative;
  counter-reset:step; padding-bottom:.75rem;
}}
.st-key-ui_step [data-testid="stRadioGroup"]::before,
.st-key-ui_step [data-testid="stRadioGroup"]::after {{
  content:""; position:absolute; left:0; bottom:0; height:3px; border-radius:3px;
}}
.st-key-ui_step [data-testid="stRadioGroup"]::before {{ right:0; background:#E2E8F0; }}
.st-key-ui_step [data-testid="stRadioGroup"]::after {{
  width:var(--inv-progress,20%);
  background:linear-gradient(90deg, var(--inv-accent), var(--inv-blue));
  transition:width .5s var(--inv-ease);
}}
.st-key-ui_step [data-testid="stRadioGroup"]:has(> label:nth-of-type(1)[data-selected="true"]) {{ --inv-progress:20%; }}
.st-key-ui_step [data-testid="stRadioGroup"]:has(> label:nth-of-type(2)[data-selected="true"]) {{ --inv-progress:40%; }}
.st-key-ui_step [data-testid="stRadioGroup"]:has(> label:nth-of-type(3)[data-selected="true"]) {{ --inv-progress:60%; }}
.st-key-ui_step [data-testid="stRadioGroup"]:has(> label:nth-of-type(4)[data-selected="true"]) {{ --inv-progress:80%; }}
.st-key-ui_step [data-testid="stRadioGroup"]:has(> label:nth-of-type(5)[data-selected="true"]) {{ --inv-progress:100%; }}
.st-key-ui_step [data-testid="stRadioOption"] {{
  flex:1 1 0; margin:0; padding:.6rem .5rem .6rem .4rem; border-radius:10px;
  counter-increment:step; display:flex; align-items:center; gap:.5rem;
  cursor:pointer; transition:background-color .25s ease; min-width:0;
}}
.st-key-ui_step [data-testid="stRadioOption"]:hover {{ background:rgba(14,124,134,.07); }}
.st-key-ui_step [data-testid="stRadioOption"] > div > div > div:first-child {{ display:none; }}
.st-key-ui_step [data-testid="stRadioOption"]::before {{
  content:counter(step); flex:none; width:1.9rem; height:1.9rem; border-radius:50%;
  display:inline-flex; align-items:center; justify-content:center;
  font-weight:800; font-size:.85rem;
  background:#E8EDF3; color:var(--inv-muted);
  transition:background-color .3s ease, color .3s ease, box-shadow .3s ease;
}}
.st-key-ui_step [data-testid="stRadioOption"]:has(~ [data-selected="true"])::before {{
  content:"\\2713"; background:var(--inv-accent); color:#fff;
}}
.st-key-ui_step [data-testid="stRadioOption"][data-selected="true"]::before {{
  background:var(--inv-ink); color:#fff;
  box-shadow:0 0 0 4px rgba(14,124,134,.2);
}}
.st-key-ui_step [data-testid="stRadioOption"] p {{
  font-weight:650; color:var(--inv-muted); font-size:.9rem; line-height:1.25;
}}
.st-key-ui_step [data-testid="stRadioOption"][data-selected="true"] p {{
  color:var(--inv-ink); font-weight:750;
}}
@media (max-width:760px) {{
  .st-key-ui_step [data-testid="stRadioOption"] p {{ display:none; }}
  .st-key-ui_step [data-testid="stRadioOption"][data-selected="true"] {{ flex:3 1 auto; }}
  .st-key-ui_step [data-testid="stRadioOption"][data-selected="true"] p {{ display:block; white-space:nowrap; }}
  [data-testid="stMetricValue"] {{ font-size:1.3rem; }}
}}

/* ── Cards ─────────────────────────────────────────────────────────────── */
[class*="st-key-inv_card"] {{
  background:var(--inv-surface) !important;
  border:1px solid var(--inv-line) !important;
  border-radius:var(--inv-radius) !important;
  box-shadow:var(--inv-shadow) !important;
  padding:1.1rem 1.2rem !important;
}}

/* ── Decision Result Card ───────────────────────────────────────────────── */
.inv-decision-card {{
  background:var(--inv-surface); border:1px solid var(--inv-line);
  border-radius:var(--inv-radius-lg); box-shadow:var(--inv-shadow-lg);
  padding:1.6rem 1.8rem; margin-bottom:1rem;
  animation:inv-rise .5s var(--inv-ease) both;
}}
.inv-decision-label {{
  font-size:.74rem; font-weight:700; text-transform:uppercase;
  letter-spacing:.14em; color:var(--inv-muted); margin-bottom:.3rem;
}}
.inv-decision-verdict {{
  font-size:3rem; font-weight:900; line-height:1; letter-spacing:-.03em;
  margin-bottom:.5rem;
}}
.inv-decision-verdict.buy  {{ color:{GREEN}; }}
.inv-decision-verdict.hold {{ color:{AMBER}; }}
.inv-decision-verdict.sell {{ color:{RED}; }}
.inv-decision-verdict.observe {{ color:{BLUE}; }}
.inv-confidence-bar {{
  height:8px; border-radius:4px; background:#E8EDF3;
  margin:.6rem 0 .3rem; overflow:hidden;
}}
.inv-confidence-bar-fill {{
  height:100%; border-radius:4px;
  background:linear-gradient(90deg, var(--inv-accent), var(--inv-blue));
  transition:width .6s var(--inv-ease);
}}

/* ── Summary tiles ──────────────────────────────────────────────────────── */
.inv-tiles {{
  display:grid; grid-template-columns:repeat(auto-fit, minmax(200px,1fr));
  gap:.85rem; margin:.5rem 0 1rem;
}}
.inv-tile {{
  background:var(--inv-surface); border:1px solid var(--inv-line);
  border-radius:var(--inv-radius); box-shadow:var(--inv-shadow);
  padding:1rem 1.1rem; position:relative; overflow:hidden;
  animation:inv-rise .5s var(--inv-ease) both;
}}
.inv-tile::before {{
  content:""; position:absolute; inset:0 auto 0 0;
  width:3px; background:var(--tile, var(--inv-accent));
}}
.inv-tile:nth-child(2) {{ animation-delay:.07s; }}
.inv-tile:nth-child(3) {{ animation-delay:.14s; }}
.inv-tile:nth-child(4) {{ animation-delay:.21s; }}
.inv-tile .k {{
  font-size:.72rem; text-transform:uppercase; letter-spacing:.12em;
  color:var(--inv-muted); font-weight:700; margin-bottom:.2rem;
}}
.inv-tile .v {{ font-size:1.4rem; font-weight:800; color:var(--inv-ink); line-height:1.2; }}
.inv-tile .t {{ font-size:.82rem; color:var(--inv-ink-soft); margin-top:.25rem; line-height:1.45; }}

/* ── Pipeline flow steps ────────────────────────────────────────────────── */
.inv-flow {{
  display:grid; grid-template-columns:repeat(auto-fit, minmax(170px,1fr));
  gap:.75rem; margin:.5rem 0 1rem;
}}
.inv-flow > div {{
  border-radius:var(--inv-radius); padding:.85rem 1rem;
  font-size:.88rem; line-height:1.5;
}}
.inv-flow > div b {{ display:block; font-size:.82rem; margin-bottom:.3rem; }}

/* ── Analysis header bar ────────────────────────────────────────────────── */
.inv-analysis-bar {{
  display:flex; align-items:center; gap:.85rem; flex-wrap:wrap;
  background:var(--inv-surface); border:1px solid var(--inv-line);
  border-radius:var(--inv-radius); padding:.75rem 1.1rem;
  box-shadow:var(--inv-shadow); margin-bottom:.75rem;
  animation:inv-fade .4s ease-out both;
}}
.inv-ticker {{
  font-size:1.2rem; font-weight:900; letter-spacing:.04em;
  color:var(--inv-ink); background:#EEF2F7;
  padding:.2rem .65rem; border-radius:7px;
}}
.inv-analysis-bar .meta {{ font-size:.87rem; color:var(--inv-ink-soft); }}
.inv-analysis-bar .meta b {{ color:var(--inv-ink); font-weight:700; }}
.inv-analysis-bar .sp {{ flex:1; }}

/* ── Type helpers ───────────────────────────────────────────────────────── */
.eyebrow {{
  color:var(--inv-accent); font-size:.74rem; font-weight:750;
  text-transform:uppercase; letter-spacing:.18em; margin:.3rem 0 .1rem;
}}
.summary {{
  font-size:1.08rem; max-width:720px; color:var(--inv-ink-soft); line-height:1.65;
}}
.inv-lede {{
  font-size:1rem; color:var(--inv-ink-soft); margin:.1rem 0 .6rem;
  max-width:820px; line-height:1.6;
}}
.inv-section-title {{
  font-size:1.1rem; font-weight:700; color:var(--inv-ink);
  border-bottom:2px solid var(--inv-accent); padding-bottom:.35rem;
  margin-bottom:.9rem; display:inline-block;
}}
.quiet-note {{
  padding:.7rem 1rem; border-left:3px solid var(--inv-amber);
  background:#FFFBEB; color:#78350F;
  border-radius:0 8px 8px 0; font-size:.88rem; margin:.8rem 0;
}}
.scope-line {{
  color:var(--inv-muted); font-size:.78rem;
  border-top:1px solid var(--inv-line); padding-top:.7rem; margin-top:1.5rem;
}}

/* ── Confidence gauge ───────────────────────────────────────────────────── */
.inv-gauge {{ margin:.4rem 0 .5rem; }}
.inv-gauge .g-row {{ position:relative; height:1.5rem; margin:.18rem 0; }}
.inv-gauge .g-row span {{
  position:absolute; font-size:.78rem; color:var(--inv-ink-soft);
  font-weight:600; transform:translateX(-50%); white-space:nowrap;
}}
.inv-gauge .g-row.scale span {{ font-size:.74rem; color:var(--inv-muted); }}
.inv-gauge .g-row.scale .start {{ left:0; transform:none; }}
.inv-gauge .g-row.scale .end   {{ right:0; left:auto; transform:none; }}
.inv-gauge .g-track {{
  position:relative; height:12px; background:#E2E8F0;
  border-radius:6px; overflow:visible; margin:.2rem 0;
}}
.inv-gauge .g-band {{
  position:absolute; height:100%; background:rgba(14,124,134,.15);
  border-radius:6px;
}}
.inv-gauge .g-fill {{
  position:absolute; height:100%; left:0;
  background:linear-gradient(90deg, var(--inv-accent), var(--inv-blue));
  border-radius:6px; transition:width .6s var(--inv-ease);
  animation:inv-grow .6s var(--inv-ease) both;
}}
.inv-gauge .g-tick {{ position:absolute; height:20px; top:-4px; bottom:-4px; }}
.inv-gauge .g-tick.chance {{ background:var(--inv-muted); width:1px; top:-3px; bottom:-3px; }}
.inv-gauge .g-tick.tau    {{ background:var(--inv-ink); width:2px; margin-left:-1px; animation:inv-fade .6s .3s both; }}
.inv-gauge .g-verdict {{ margin:.5rem 0 0; font-size:.92rem; color:var(--inv-ink); }}
.inv-gauge .g-verdict b {{ font-weight:750; }}
.inv-gauge .g-note {{ margin:.2rem 0 0; font-size:.8rem; color:#7A2E1F; }}

/* ── Chart legend ───────────────────────────────────────────────────────── */
.inv-legend {{
  display:flex; flex-wrap:wrap; gap:.3rem 1rem;
  font-size:.8rem; color:var(--inv-ink-soft); margin:.15rem 0 .3rem;
}}
.inv-legend span {{ display:inline-flex; align-items:center; gap:.35rem; }}
.inv-legend i {{ display:inline-block; width:13px; height:9px; border-radius:3px; }}
.inv-legend i.line {{ height:3px; border-radius:2px; }}
.inv-chart-title {{ font-weight:700; color:var(--inv-ink); font-size:.97rem; margin:.1rem 0; }}
.inv-chart-sub {{ color:var(--inv-muted); font-size:.82rem; margin-bottom:.2rem; }}

/* ── Decision helper Q&A ────────────────────────────────────────────────── */
.inv-helper-head {{
  display:flex; align-items:baseline; gap:.6rem; flex-wrap:wrap; margin:.2rem 0 .1rem;
}}
.inv-helper-head b {{ font-size:1.05rem; color:var(--inv-ink); }}
.inv-helper-head span {{ color:var(--inv-muted); font-size:.86rem; }}
.inv-answer {{
  background:linear-gradient(180deg,#F8FBFF,#F0F6FF); border:1px solid #C7DDF5;
  border-radius:12px; padding:.85rem 1rem .75rem; margin:.4rem 0 .5rem;
  animation:inv-rise .4s var(--inv-ease) both;
}}
.inv-answer .q {{
  display:inline-block; background:var(--inv-ink); color:#fff;
  border-radius:10px 10px 10px 3px; padding:.28rem .7rem;
  font-weight:700; font-size:.87rem; margin-bottom:.5rem;
}}
.inv-answer p {{ margin:.3rem 0; color:var(--inv-ink); font-size:.93rem; }}
.inv-answer ol {{ margin:.25rem 0 .35rem 1.1rem; padding:0; }}
.inv-answer li {{ margin:.12rem 0; font-size:.91rem; }}
.inv-answer .num {{ font-variant-numeric:tabular-nums; font-weight:700; }}

/* ── Chips ──────────────────────────────────────────────────────────────── */
.inv-chip {{
  display:inline-flex; align-items:center; gap:.38rem;
  padding:.2rem .65rem; border-radius:999px;
  font-size:.78rem; font-weight:700; letter-spacing:.01em;
  line-height:1.4; white-space:nowrap; vertical-align:middle;
}}
.inv-chip .dot {{ width:.45rem; height:.45rem; border-radius:50%; display:inline-block; }}
.inv-chip.lg {{ font-size:.9rem; padding:.32rem .88rem; }}
.inv-chip.pop {{ animation:inv-pop .4s var(--inv-ease) both; }}

/* ── Native widget polish ───────────────────────────────────────────────── */
[data-testid="stMetric"] {{ padding:.15rem 0 .3rem; }}
[data-testid="stMetricLabel"] p {{
  font-size:.74rem !important; text-transform:uppercase;
  letter-spacing:.12em; color:var(--inv-muted) !important; font-weight:700 !important;
}}
[data-testid="stMetricValue"] {{
  font-size:1.55rem; font-weight:800; color:var(--inv-ink);
}}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * {{
  white-space:normal !important; overflow-wrap:anywhere;
  overflow:visible !important; text-overflow:clip !important; line-height:1.25;
}}
.stButton button, .stFormSubmitButton button {{
  min-height:2.6rem; height:auto; white-space:normal;
  border-radius:9px; font-weight:700;
  transition:transform .12s ease, box-shadow .18s ease, background-color .18s ease;
}}
.stButton button:hover {{ transform:translateY(-1px); box-shadow:0 4px 12px rgba(15,28,46,.12); }}
[data-testid="stExpander"] details {{
  border-radius:11px !important; border-color:var(--inv-line) !important;
  background:var(--inv-surface);
}}
[data-testid="stExpander"] summary p {{ font-weight:700; }}
.stCode pre {{ white-space:pre-wrap; overflow-wrap:anywhere; }}
[data-testid="stAlert"] {{ border-radius:11px; }}

/* ── Sub-nav pill tabs (evidence family, findings radio) ─────────────────── */
.st-key-ui_family [data-testid="stRadioGroup"],
.st-key-ui_study  [data-testid="stRadioGroup"],
.st-key-ui_finding [data-testid="stRadioGroup"] {{
  background:#EDF0F5; border-radius:10px; padding:.22rem; gap:.22rem;
  display:inline-flex; flex-wrap:wrap;
}}
.st-key-ui_family [data-testid="stRadioOption"],
.st-key-ui_study  [data-testid="stRadioOption"],
.st-key-ui_finding [data-testid="stRadioOption"] {{
  margin:0; padding:.35rem .85rem; border-radius:8px;
  transition:background-color .2s ease, box-shadow .2s ease;
}}
.st-key-ui_family [data-testid="stRadioOption"] > div > div > div:first-child,
.st-key-ui_study  [data-testid="stRadioOption"] > div > div > div:first-child,
.st-key-ui_finding [data-testid="stRadioOption"] > div > div > div:first-child {{ display:none; }}
.st-key-ui_family [data-selected="true"],
.st-key-ui_study  [data-selected="true"],
.st-key-ui_finding [data-selected="true"] {{
  background:var(--inv-surface); box-shadow:0 1px 4px rgba(15,28,46,.12);
}}
.st-key-ui_family [data-testid="stRadioOption"] p,
.st-key-ui_study  [data-testid="stRadioOption"] p,
.st-key-ui_finding [data-testid="stRadioOption"] p {{ font-weight:700; }}

/* ── Helper suggestion chips ────────────────────────────────────────────── */
.st-key-ui_helper button {{
  border-radius:999px !important; border:1px solid #BFCFE8 !important;
  background:#F0F6FD !important; color:#1D4ED8 !important;
  font-weight:700; transition:background-color .18s ease, transform .12s ease;
}}
.st-key-ui_helper button:hover {{ transform:translateY(-1px); background:#E0EDFC !important; }}
.st-key-ui_helper button[aria-checked="true"],
.st-key-ui_helper button[data-selected="true"] {{
  background:var(--inv-ink) !important; color:#fff !important;
  border-color:var(--inv-ink) !important;
}}
.st-key-ui_helper button[data-selected="true"] p {{ color:#fff !important; }}

/* ── Dashboard section cards ────────────────────────────────────────────── */
.inv-dash-section {{
  background:var(--inv-surface); border:1px solid var(--inv-line);
  border-radius:var(--inv-radius-lg); box-shadow:var(--inv-shadow);
  padding:1.4rem 1.6rem; margin-bottom:1.1rem;
  animation:inv-rise .45s var(--inv-ease) both;
}}
.inv-dash-section-title {{
  font-size:1rem; font-weight:800; color:var(--inv-ink);
  text-transform:uppercase; letter-spacing:.08em;
  margin-bottom:1rem; display:flex; align-items:center; gap:.5rem;
}}
.inv-dash-section-title span {{
  display:inline-flex; width:6px; height:6px; border-radius:50%;
  background:var(--inv-accent);
}}

/* ── Step content wrapper ───────────────────────────────────────────────── */
.inv-step-wrap {{
  background:var(--inv-surface); border:1px solid var(--inv-line);
  border-radius:var(--inv-radius-lg); padding:1.6rem 1.8rem;
  box-shadow:var(--inv-shadow); margin-top:.6rem;
  animation:inv-rise .4s var(--inv-ease) both;
}}
.inv-step-header {{
  border-bottom:1px solid var(--inv-line); padding-bottom:.85rem; margin-bottom:1.1rem;
}}
.inv-step-num {{
  font-size:.74rem; font-weight:700; text-transform:uppercase;
  letter-spacing:.16em; color:var(--inv-accent); margin-bottom:.2rem;
}}
.inv-step-title {{
  font-size:1.5rem; font-weight:800; color:var(--inv-ink); line-height:1.2;
}}
.inv-step-desc {{ font-size:.92rem; color:var(--inv-ink-soft); margin-top:.3rem; line-height:1.6; }}

/* ── Report card (final step) ───────────────────────────────────────────── */
.inv-report-card {{
  border:2px solid var(--inv-accent); border-radius:var(--inv-radius-lg);
  background:linear-gradient(135deg,#F0FAFA 0%,#FFFFFF 100%);
  padding:1.5rem 1.8rem; margin:.5rem 0 1rem;
  animation:inv-rise .5s var(--inv-ease) both;
}}
.inv-report-verdict {{
  font-size:1.1rem; font-weight:700; color:var(--inv-ink); margin-bottom:.5rem;
}}
.inv-report-meta {{
  font-size:.85rem; color:var(--inv-ink-soft); line-height:1.65;
}}

/* ── Research / findings area ───────────────────────────────────────────── */
.inv-research-banner {{
  background:linear-gradient(90deg, {INK} 0%, #162d4a 100%);
  border-radius:var(--inv-radius); padding:.9rem 1.3rem;
  margin-bottom:1rem; display:flex; align-items:center; gap:1rem;
  flex-wrap:wrap;
}}
.inv-research-banner-title {{
  font-size:1rem; font-weight:800; color:#fff; flex:1 1 auto;
}}
.inv-research-banner-sub {{ font-size:.83rem; color:rgba(255,255,255,.65); }}

/* ── Responsive tweaks ──────────────────────────────────────────────────── */
@media (max-width:760px) {{
  .inv-hero {{ padding:2rem 1.4rem 2rem; }}
  .inv-hero h1 {{ font-size:1.75rem !important; }}
  .inv-hero-sub {{ font-size:.93rem; }}
  .inv-decision-verdict {{ font-size:2.2rem; }}
  .inv-dash-section {{ padding:1rem 1.1rem; }}
  .inv-step-wrap {{ padding:1.1rem 1.2rem; }}
}}
"""

# ── SVG Logo ─────────────────────────────────────────────────────────────
LOGO = (
    '<svg width="26" height="26" viewBox="0 0 28 28" aria-hidden="true" fill="none">'
    '<rect x="3" y="11" width="4" height="10" rx="1.5" fill="#11998E"/>'
    '<line x1="5" y1="7" x2="5" y2="24" stroke="#11998E" stroke-width="1.6" stroke-linecap="round"/>'
    '<rect x="12" y="13" width="4" height="7" rx="1.5" fill="#D9544D"/>'
    '<line x1="14" y1="9" x2="14" y2="23" stroke="#D9544D" stroke-width="1.6" stroke-linecap="round"/>'
    '<rect x="21" y="6" width="4" height="12" rx="1.5" fill="#11998E"/>'
    '<line x1="23" y1="3" x2="23" y2="21" stroke="#11998E" stroke-width="1.6" stroke-linecap="round"/>'
    '<path d="M2 25 L10 18 L15 21.5 L26 11" stroke="#F0A010" stroke-width="2.2"'
    ' stroke-linecap="round" stroke-linejoin="round"/>'
    '</svg>'
)


# ── Public API ────────────────────────────────────────────────────────────

def inject():
    """Inject stylesheet once per run."""
    st.html('<style>' + CSS + '</style>')


def header_html():
    """Professional platform header — no academic labels in the product UI."""
    return (
        '<div class="inv-platform-header">'
        '  <div class="inv-brand">'
        '    <span class="inv-logo">' + LOGO + '</span>'
        '    <div>'
        '      <div class="inv-wordmark">INVESTIFY</div>'
        '      <div class="inv-platform-desc">AI-Powered Stock Research &amp; Investment Insights</div>'
        '    </div>'
        '  </div>'
        '  <div class="inv-header-right">'
        '    <span class="inv-disclaimer-badge">Educational Use Only &middot; Not Financial Advice</span>'
        '  </div>'
        '</div>'
    )


def chip(label, kind=None, *, large=False, pop=False):
    """Status chip: Observe / Buy / Hold / Sell / good / bad / neutral / info."""
    wash, text, mark = CHIPS.get(kind or label, CHIPS['info'])
    icon = CHIP_ICONS.get(kind or '', '')
    lead = (f'<span aria-hidden="true">{icon}</span>' if icon
            else f'<span class="dot" style="background:{mark}"></span>')
    classes = 'inv-chip' + (' lg' if large else '') + (' pop' if pop else '')
    return f'<span class="{classes}" style="background:{wash};color:{text}">{lead}{escape(label)}</span>'


def eyebrow(text):
    return f'<div class="eyebrow">{escape(text)}</div>'


def tiles(items):
    """Summary tiles: (key, value, text, colour, chip_html_or_empty)."""
    cells = []
    for key, value, text, colour, badge in items:
        cells.append(
            f'<div class="inv-tile" style="--tile:{colour}">'
            f'<div class="k">{escape(key)}</div>'
            f'<div class="v">{escape(value)}</div>'
            f'<div class="t">{escape(text)}</div>'
            + (f'<div style="margin-top:.4rem">{badge}</div>' if badge else '')
            + '</div>'
        )
    return '<div class="inv-tiles">' + ''.join(cells) + '</div>'


def flow(items):
    """Numbered pipeline-stage grid: (title, text, wash, strong)."""
    return '<div class="inv-flow">' + ''.join(
        f'<div style="background:{wash}">'
        f'<b style="color:{strong}">{escape(title)}</b>{escape(text)}</div>'
        for title, text, wash, strong in items
    ) + '</div>'


def hero_html():
    """Full hero section with headline, subtext, and CTAs."""
    return """
<div class="inv-hero">
  <div class="inv-hero-eyebrow">AI-Powered Investment Research</div>
  <h1>Make Smarter Investment Decisions</h1>
  <p class="inv-hero-sub">
    Analyze stocks using AI-powered market sentiment, historical price data, and
    evidence-backed research. Understand whether a stock receives a Buy, Hold, or Sell
    assessment — and exactly why.
  </p>
</div>
"""


def journey_html():
    """Three-stage user journey overview."""
    steps = [
        ('01', 'Select a Stock', 'Choose the company or ticker you want to analyze from our supported dataset.'),
        ('02', 'Analyze the Market', 'Investify evaluates historical price data, news sentiment, model signals, and 11 evidence inputs.'),
        ('03', 'Explore Your Results', 'Review the Buy / Hold / Sell assessment, supporting evidence, confidence level, and risk profile.'),
    ]
    cells = ''.join(
        f'<div class="inv-journey-step">'
        f'<div class="inv-journey-num">{n}</div>'
        f'<div class="inv-journey-title">{escape(t)}</div>'
        f'<div class="inv-journey-text">{escape(d)}</div>'
        f'</div>'
        for n, t, d in steps
    )
    return f'<div class="inv-journey">{cells}</div>'


def case_bar(ticker, day, horizon, source, action):
    """Active analysis bar shown above the step navigator."""
    return (
        f'<div class="inv-analysis-bar">'
        f'<span class="inv-ticker">{escape(ticker)}</span>'
        f'<span class="meta"><b>{escape(day)}</b> &middot; {horizon}-session horizon'
        f' &middot; <span title="{escape(source)}">{escape(source)}</span></span>'
        f'<span class="sp"></span>'
        f'<span class="meta">Assessment</span>&nbsp;{chip(action, pop=True)}'
        f'</div>'
    )


def step_header_html(number, total, kicker, title, description=''):
    """Card-style step header with number badge."""
    desc_html = f'<div class="inv-step-desc">{escape(description)}</div>' if description else ''
    return (
        f'<div class="inv-step-header">'
        f'<div class="inv-step-num">Step {number} of {total} &mdash; {escape(kicker)}</div>'
        f'<div class="inv-step-title">{escape(title)}</div>'
        f'{desc_html}'
        f'</div>'
    )


def legend(items):
    """Chart legend: (label, colour, kind) — kind is 'box', 'line', or 'wash'."""
    parts = []
    for label, colour, kind in items:
        style_attr = (f'background:{colour}' +
                      (';border:1px solid rgba(15,28,46,.15)' if kind == 'wash' else ''))
        parts.append(
            f'<span><i class="{"line" if kind == "line" else ""}" style="{style_attr}"></i>'
            f'{escape(label)}</span>'
        )
    return '<div class="inv-legend">' + ''.join(parts) + '</div>'


def chart_heading(title, subtitle=''):
    return (
        f'<div class="inv-chart-title">{escape(title)}</div>'
        + (f'<div class="inv-chart-sub">{escape(subtitle)}</div>' if subtitle else '')
    )


def _pos(value):
    return f'{min(max(value, 0.0), 1.0) * 100:.2f}%'


def _label_pos(value):
    return f'{min(max(value, 0.09), 0.91) * 100:.2f}%'


def gauge(confidence, *, band, threshold=None, allowance=None,
          chance=1 / 3, eligible=True, action='Observe', decision=''):
    """Animated calibrated-confidence gauge."""
    low, high = band
    marks = [
        f'<div class="g-band" style="left:{_pos(low)};width:{(high - low) * 100:.2f}%"></div>',
        f'<div class="g-fill" style="width:{_pos(confidence)}"></div>',
        f'<div class="g-tick chance" style="left:{_pos(chance)}"></div>',
    ]
    if threshold is not None:
        marks.append(f'<div class="g-tick tau" style="left:{_pos(threshold)}"></div>')
        need = f'Profile needs {threshold:.1%} (R = {allowance:.3f})'
        bottom = f'<span style="left:{_label_pos(threshold)}">{escape(need)}</span>'
    else:
        bottom = (f'<span style="left:{_label_pos((low + high) / 2)}">'
                  f'Profiles need {low:.0%} to {high:.0%}</span>')
    top   = f'<span style="left:{_label_pos(confidence)}">Model {confidence:.1%}</span>'
    scale = (f'<span class="start">0%</span>'
             f'<span style="left:{_pos(chance)}">chance {chance:.0%}</span>'
             f'<span class="end">100%</span>')
    if not eligible:
        verdict = ('<p class="g-verdict"><b>Observe</b>: this archived calibration is a '
                   'diagnosed failure, so no confidence level unlocks a direction.</p>')
    elif decision == 'Hold':
        verdict = f'<p class="g-verdict"><b>{escape(action)}</b>: the model class is Hold, which has no direction.</p>'
    elif threshold is None:
        verdict = (f'<p class="g-verdict"><b>Observe</b>: no profile is applied. Even the most '
                   f'tolerant profile needs {low:.1%}; the model gives {confidence:.1%}.</p>')
    elif action == 'Observe':
        gap  = '' if allowance == 0 else f', {max(threshold - confidence, 0) * 100:.1f} points short'
        rule = ' At R = 0 the policy never shows a direction.' if allowance == 0 else ''
        verdict = (f'<p class="g-verdict"><b>Observe</b>: {confidence:.1%} is below the '
                   f'{threshold:.1%} this profile needs{gap}.{rule}</p>')
    else:
        verdict = (f'<p class="g-verdict"><b>{escape(action)}</b>: {confidence:.1%} reaches the '
                   f'{threshold:.1%} this profile needs. A research label, not advice.</p>')
    label = (f'Calibrated confidence {confidence:.1%}; ' +
             (f'this profile needs {threshold:.1%}' if threshold is not None
              else f'profiles need {low:.0%} to {high:.0%}'))
    return (
        f'<div class="inv-gauge" role="img" aria-label="{escape(label)}">'
        f'<div class="g-row top">{top}</div>'
        f'<div class="g-track">{"".join(marks)}</div>'
        f'<div class="g-row bottom">{bottom}</div>'
        f'<div class="g-row scale">{scale}</div>'
        f'{verdict}'
        f'</div>'
    )


def answer(question, paragraphs, items=()):
    body = ''.join(f'<p>{escape(p)}</p>' for p in paragraphs[:1])
    if items:
        body += '<ol>' + ''.join(f'<li>{escape(i)}</li>' for i in items) + '</ol>'
    body += ''.join(f'<p>{escape(p)}</p>' for p in paragraphs[1:])
    return f'<div class="inv-answer"><div class="q">{escape(question)}</div>{body}</div>'


def research_banner(title, subtitle=''):
    """Dark banner used at the top of the Research & Design sections."""
    sub_html = f'<div class="inv-research-banner-sub">{escape(subtitle)}</div>' if subtitle else ''
    return (
        f'<div class="inv-research-banner">'
        f'<div>'
        f'<div class="inv-research-banner-title">{escape(title)}</div>'
        f'{sub_html}'
        f'</div>'
        f'</div>'
    )
