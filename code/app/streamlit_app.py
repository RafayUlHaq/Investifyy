"""Investify — AI-Powered Stock Research & Investment Insights.

Entry point. Sets page config, injects the design system, renders the
platform header and top-level navigation, then dispatches to the selected
page. All backend logic lives in presenter.py and the src/investify package.
"""
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT))

from app import presenter, presenter_style as style  # noqa: E402

st.set_page_config(
    page_title='Investify — Stock Research Platform',
    page_icon=':material/candlestick_chart:',
    layout='wide',
    initial_sidebar_state='collapsed',
)

style.inject()
st.markdown(style.header_html(), unsafe_allow_html=True)

# ── Top navigation ────────────────────────────────────────────────────────
NAV_PAGES  = ('Dashboard', 'Analyze Stock', 'About')
NAV_LABELS = {
    'Dashboard':     'Dashboard',
    'Analyze Stock': 'Analyze Stock',
    'About':         'About Investify',
}

# Map new nav keys to the internal presenter page keys
_PAGE_MAP = {
    'Dashboard':     'Overview',
    'Analyze Stock': 'Walkthrough',
    'About':         'Design',
}
_REVERSE_MAP = {v: k for k, v in _PAGE_MAP.items()}

# Sync legacy ui_page key with new nav key
if st.session_state.get('ui_page') in _PAGE_MAP.values():
    _default_nav = _REVERSE_MAP.get(st.session_state['ui_page'], 'Dashboard')
else:
    _default_nav = 'Dashboard'

if st.session_state.get('_nav_page') not in NAV_PAGES:
    st.session_state['_nav_page'] = _default_nav

nav = st.segmented_control(
    'Navigation',
    NAV_PAGES,
    default=None,
    key='_nav_page',
    label_visibility='collapsed',
    width='stretch',
    format_func=NAV_LABELS.get,
)

selected = nav or st.session_state.get('_nav_page', 'Dashboard')

# Keep legacy ui_page in sync so navigate() calls inside presenter still work
st.session_state['ui_page'] = _PAGE_MAP.get(selected, 'Overview')

# ── Dispatch ──────────────────────────────────────────────────────────────
{
    'Dashboard':     presenter.dashboard,
    'Analyze Stock': presenter.analyze,
    'About':         presenter.about,
}.get(selected, presenter.dashboard)()

# ── Persistent footer disclaimer ─────────────────────────────────────────
st.markdown(
    '<div class="scope-line">'
    'Five trading-session horizon. Research and educational output only. '
    'No investment advice or order execution. '
    'Recorded model results do not establish useful predictive performance.'
    '</div>',
    unsafe_allow_html=True,
)
