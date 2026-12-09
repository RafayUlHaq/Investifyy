"""Investify presenter — all page and step renderers.

Every public function here is called by streamlit_app.py.  All backend
logic (models, calibration, risk scoring, explanation verification) lives in
src/investify/ and is called unchanged through presenter_data.py.

Page map
────────
dashboard()      → landing hero + stock selection + how-it-works
analyze()        → 5-step analysis workflow (stock setup → decision →
                   evidence → risk profile → explanation + report)
research()       → research findings (company audit, Gate B, C3)
about()          → architecture, design docs, mid-1 studies

Internal step renderers (called by analyze())
─────────────────────────────────────────────
step_setup()          Step 1  stock selection & analysis setup
step_decision()       Step 2  investment decision
step_evidence()       Step 3  supporting evidence
step_risk()           Step 4  risk profile
step_explanation()    Step 5  explanation & final report

All five step renderers are thin wrappers around the original view
functions that add professional framing without changing any backend call.
"""
import hashlib
import json
from dataclasses import replace
from pathlib import Path

import pandas as pd
import streamlit as st

from app import presenter_charts as charts
from app import presenter_data as data
from app import presenter_style as style
from investify.explain.context import build_context
from investify.explain.template import Explanation, render, render_guided
from investify.explain.pipeline import emit
from investify.risk_profile_gl import (
    CAPACITY_OPTIONS, GL_ITEMS, score_profile, example_answers, apply_risk_policy,
)

# ── Constants ─────────────────────────────────────────────────────────────
# Legacy keys kept so navigate() still works from buttons inside views
PAGES       = ('Overview', 'Walkthrough', 'Findings', 'Experiments', 'Design')
PAGE_LABELS = {
    'Overview':    'Overview',
    'Walkthrough': 'Walkthrough',
    'Findings':    'Research findings',
    'Experiments': 'Mid-1 studies',
    'Design':      'Design',
}
STEPS = ('Onboarding', 'Decision', 'Evidence', 'Risk profile', 'Explanation check')

# Human-readable step labels for the professional UI
STEP_LABELS = {
    'Onboarding':        'Stock Setup',
    'Decision':          'Investment Decision',
    'Evidence':          'Supporting Evidence',
    'Risk profile':      'Risk Profile',
    'Explanation check': 'Research Report',
}
STEP_DESCS = {
    'Onboarding':
        'Select the stock and analysis date you want to investigate.',
    'Decision':
        'Review the model\'s Buy / Hold / Sell assessment, calibrated confidence, '
        'and historical price context.',
    'Evidence':
        'Explore the 11 input signals that drove the model\'s raw score.',
    'Risk profile':
        'Complete 18 questions to set your confidence threshold and see '
        'how your risk profile affects the policy outcome.',
    'Explanation check':
        'Review the final research report with evidence validation and '
        'explanation verification.',
}

FINDINGS    = ('Company audit', 'Gate B', 'C3 divergence')
ASSETS      = Path(__file__).parent / 'assets'
LOAD_ERRORS = (OSError, KeyError, TypeError, ValueError, StopIteration)


# ── Utilities ─────────────────────────────────────────────────────────────

def html(markup: str):
    st.markdown(markup, unsafe_allow_html=True)


def chart(figure):
    st.altair_chart(figure, theme=None, width='stretch')


def navigate(page, step=None):
    """Navigate to a presenter page (and optionally a walkthrough step).

    Also syncs the new nav key so the top segmented-control updates.
    """
    if page not in PAGES:
        raise ValueError('Unknown workspace')
    st.session_state['ui_page'] = page

    # Sync new nav key
    _nav_map = {
        'Overview':    'Dashboard',
        'Walkthrough': 'Analyze Stock',
        'Findings':    'About',
        'Experiments': 'About',
        'Design':      'About',
    }
    st.session_state['_nav_page'] = _nav_map.get(page, 'Dashboard')

    if step is not None:
        if step not in STEPS:
            raise ValueError('Unknown walkthrough step')
        st.session_state['ui_step'] = step


# ── Risk profile helpers (unchanged logic) ────────────────────────────────

def profile_example(index):
    st.session_state['ui_profile_epoch'] = st.session_state.get('ui_profile_epoch', 0) + 1
    values = {
        'horizon': '5+ years', 'buffer': '6+ months',
        'stability': 'Salaried and stable', 'dependants': '0', 'age': '18-30',
    }
    for key, value in values.items():
        st.session_state['ui_profile_' + key] = value
    answers = example_answers(index)
    for i, (_, options, _) in enumerate(GL_ITEMS):
        st.session_state[f'ui_tolerance_{i}'] = options[answers[i]]
    st.session_state['ui_profile'] = score_profile(values, answers)
    st.session_state['ui_profile_kind'] = (
        'Fictional example: cautious' if index == 0 else 'Fictional example: higher tolerance'
    )


def clear_profile():
    st.session_state['ui_profile_epoch'] = st.session_state.get('ui_profile_epoch', 0) + 1
    for name in CAPACITY_OPTIONS:
        st.session_state['ui_profile_' + name] = None
    for i in range(len(GL_ITEMS)):
        st.session_state[f'ui_tolerance_{i}'] = None
    st.session_state.pop('ui_profile', None)
    st.session_state.pop('ui_profile_kind', None)


def choose_case():
    """Source and session pickers. Returns (collection, record, error).

    When called outside step_setup (i.e. from steps 2-5), renders a minimal
    collapsed expander so the user can still change the case without it
    dominating the view.
    """
    source = st.session_state.get('ui_source', list(data.SOURCES)[0])
    if source not in data.SOURCES:
        source = list(data.SOURCES)[0]
        st.session_state['ui_source'] = source

    try:
        collection = data.load_cases(source)
    except (OSError, KeyError, TypeError, ValueError) as error:
        return None, None, error

    sessions = sorted(collection.records)
    if st.session_state.get('ui_session') not in sessions:
        st.session_state['ui_session'] = sessions[-1]

    with st.expander('⚙  Change the recorded case', expanded=False):
        new_source = st.selectbox(
            'Recorded experiment',
            list(data.SOURCES),
            format_func=lambda key: data.SOURCES[key][0],
            key='ui_source',
        )
        if new_source != source:
            try:
                collection = data.load_cases(new_source)
                sessions   = sorted(collection.records)
                st.session_state['ui_session'] = sessions[-1]
            except (OSError, KeyError, TypeError, ValueError) as error:
                return None, None, error
        st.selectbox('Analysis date', sessions, key='ui_session')
        st.caption('Loads a saved model record. No live model is called or trained on this screen.')

    selected = st.session_state.get('ui_session', sessions[-1])
    return collection, collection.records[selected], None


def active_policy(collection, record):
    return data.policy_view(
        record, collection.source, st.session_state.get('ui_profile')
    )['action']


# ── Shared sub-views (unchanged backend calls) ────────────────────────────

def price_context(record, *, key, overlays=False):
    """Candlestick + volume chart for the sessions before the decision."""
    try:
        window = data.price_window(
            record.ticker, record.session_date, horizon=record.horizon_days
        )
    except (OSError, ValueError, KeyError, ImportError) as error:
        st.info('Price history is unavailable for this record.')
        st.caption(str(error))
        return
    with st.container(border=True, key=f'inv_card_price_{key}'):
        html(style.chart_heading(
            f'{record.ticker} — Historical Price Context',
            f'{len(window.bars)} trading sessions to {data.day_label(window.decision_date)} · historical context only',
        ))
        bollinger = average = False
        if overlays:
            switches = st.columns([1, 1, 3], gap='small')
            bollinger = switches[0].toggle(
                '20-day Bollinger band', value=True, key='ui_overlay_bollinger'
            )
            average = switches[1].toggle(
                '200-day average', value=True, key='ui_overlay_average'
            )
        items = [
            ('Close at or above open', charts.UP,   'box'),
            ('Close below open',       charts.DOWN, 'box'),
            ('Decision day',           'rgba(15,28,46,.10)', 'wash'),
            (f'Next {window.horizon} sessions the label looks ahead to (not shown)',
             style.AMBER_WASH, 'wash'),
        ]
        if bollinger:
            items.append(('20-day Bollinger band', 'rgba(37,99,235,.20)', 'wash'))
        if average:
            items.append(('200-day average', style.PURPLE, 'line'))
        html(style.legend(items))
        price_chart, volume_chart = charts.candlestick(
            window, bollinger=bollinger, average=average
        )
        with st.container(gap=None):
            chart(price_chart)
            chart(volume_chart)
        notes = [
            'Historical context only — not a forecast. Split-adjusted daily bars from '
            'the recorded 12 October Alpaca input; the model used data up to this day\'s close. '
            + window.label_window_text()
        ]
        if (not record.model_version.startswith(('xgboost-temperature', 'xgboost-alpaca-revision'))
                and record.feature_vector.get('rsi_14') is not None):
            notes.append(
                'This archived record was built from an earlier price download, '
                'so its indicator values can differ slightly from these bars.'
            )
        if window.short_by > 0:
            notes.append(f'Only {len(window.bars)} sessions are recorded up to this date.')
        if window.dropped:
            notes.append(f'{window.dropped} bar(s) with a missing or impossible value were left out.')
        st.caption(' '.join(notes))


def decision_helper(collection, record, view):
    with st.container(border=True, key='inv_card_helper'):
        html(
            '<div class="inv-helper-head"><b>Have a question about this result?</b>'
            '<span>Select a topic — answers are built from this record\'s actual data.</span></div>'
        )
        choice = st.pills(
            'Questions about this record',
            data.HELPER_KEYS,
            key='ui_helper',
            label_visibility='collapsed',
            format_func=lambda key: data.helper_question(key, view['action']),
        )
        if choice:
            answer = data.helper_answer(
                choice, record,
                source=collection.source,
                profile=st.session_state.get('ui_profile'),
            )
            html(style.answer(answer.question, answer.paragraphs, answer.items))
        st.caption(
            'Answers are built by fixed rules from the selected record — its probabilities, '
            'the threshold for the chosen profile, and its largest SHAP contributions.'
        )


def contribution_rows(context, names=None):
    rows = []
    for row in context['features']:
        if row['shap_value'] == 0 or (names is not None and row['feature'] not in names):
            continue
        rows.append({
            'label': row['label'],
            'shap':  row['shap_value'],
            'value': (data.plain_number(row['value']) if row['value_available'] else 'Missing'),
        })
    return rows


def headline_tiles():
    """Three Iteration 2 results as summary tiles."""
    tiles = []
    try:
        audit  = data.company_audit()
        low    = min(audit['companies'], key=lambda r: r['lowest_coverage'])
        floor  = audit['thresholds']['C1_yearly_coverage_at_least']
        passed = not audit['excluded']
        tiles.append((
            'Company audit',
            f"{len(audit['admitted'])} of {len(audit['companies'])} admitted",
            f"Lowest yearly news coverage {low['lowest_coverage']:.1%} "
            f"({low['ticker']}, {low['lowest_year']}) against a {floor:.0%} floor.",
            style.GREEN,
            style.chip('Passed' if passed else 'Some excluded',
                       'good' if passed else 'bad'),
        ))
    except LOAD_ERRORS:
        tiles.append(('Company audit', 'Unavailable',
                      'The audit receipt could not be read.', style.MUTED, ''))
    try:
        gate   = data.gate_b()
        met    = [r['key'] for r in gate['conditions'] if r['met']] + (['B4'] if gate['b4_met'] else [])
        failed = [r['key'] for r in gate['conditions'] if not r['met']] + ([] if gate['b4_met'] else ['B4'])
        verdict = 'Passed' if gate['status'] == 'passed' else 'Not passed'
        tiles.append((
            'Gate B, seven companies',
            f'{len(met)} of 4 conditions met',
            f"Met: {', '.join(met) or 'none'}. Not met: {', '.join(failed) or 'none'}. "
            f"XGBoost {gate['headline']['xgboost_macro_f1']:.4f} against random "
            f"{gate['headline']['random_macro_f1']:.4f} macro-F1.",
            style.RED,
            style.chip(verdict, 'good' if verdict == 'Passed' else 'bad'),
        ))
    except LOAD_ERRORS:
        tiles.append(('Gate B, seven companies', 'Unavailable',
                      'The Gate B receipt could not be read.', style.MUTED, ''))
    try:
        c3      = data.c3_divergence()
        primary = c3['primary']
        outcome = ('No measurable value' if c3['outcome'] == 'no_measurable_value'
                   else c3['outcome'].replace('_', ' ').capitalize())
        tiles.append((
            'C3, news vs Reddit',
            f"{data.signed(primary['mean_difference'])} macro-F1",
            f"NSD minus N at five sessions, 95% interval "
            f"{data.signed(primary['ci_lo'])} to {data.signed(primary['ci_hi'])}.",
            style.PURPLE,
            style.chip(outcome, 'neutral'),
        ))
    except LOAD_ERRORS:
        tiles.append(('C3, news vs Reddit', 'Unavailable',
                      'The C3 receipt could not be read.', style.MUTED, ''))
    return style.tiles(tiles)


# ═════════════════════════════════════════════════════════════════════════
#  PAGE 1 — DASHBOARD
# ═════════════════════════════════════════════════════════════════════════

def dashboard():
    """Landing page: hero, 3-stage journey, quick-start, platform overview."""

    # Hero
    html(style.hero_html())

    # Journey steps
    html(style.journey_html())

    st.divider()

    # Quick-start CTA
    col_cta, col_desc = st.columns([1, 2], gap='large')
    with col_cta:
        st.subheader('Ready to analyze?')
        st.write(
            'Pick a recorded NVDA case and walk through the full five-step '
            'investment analysis — decision, evidence, risk profile, and report.'
        )
        st.button(
            '▶  Start Stock Analysis',
            type='primary',
            key='ui_hero_cta',
            on_click=navigate,
            args=('Walkthrough', 'Onboarding'),
            width='stretch',
        )
        st.button(
            'View Research Findings',
            key='ui_hero_findings',
            on_click=navigate,
            args=('Findings',),
            width='stretch',
        )

    with col_desc:
        st.subheader('How the analysis is built')
        html(style.flow([
            ('1 · Risk Profile',
             '18 answers set how confident the model must be before showing a direction.',
             style.BLUE_WASH, '#1D4ED8'),
            ('2 · Stock History',
             'Daily prices provide five technical indicators as model inputs.',
             style.GREEN_WASH, '#15803D'),
            ('3 · News Sentiment',
             'FinBERT scores headlines into six sentiment signals.',
             style.AMBER_WASH, '#92400E'),
            ('4 · XGBoost Engine',
             'Calibrated Buy, Hold, and Sell probabilities from the trained model.',
             style.RED_WASH, '#991B1B'),
            ('5 · Explainable AI',
             'TreeSHAP contributions and a verifier-checked explanation.',
             style.PURPLE_WASH, '#5B21B6'),
        ]))

    st.divider()

    # Research summary
    st.subheader('What the Research Found')
    html('<p class="inv-lede">Iteration 2 evaluated seven companies on 2018–2023 data. '
         'Key findings across three result sets:</p>')
    html(headline_tiles())
    html(
        '<div class="quiet-note">'
        'The predictor has no established useful signal. Multiclass calibration preserves '
        'varied raw classes, but nearly uniform probabilities require abstention, '
        'so the policy shows Observe. This is disclosed explicitly throughout the analysis.'
        '</div>'
    )

    more1, more2, _ = st.columns([1, 1, 2], gap='small')
    more1.button(
        'Mid-1 Studies',
        key='ui_dash_mid1',
        on_click=navigate,
        args=('Experiments',),
        width='stretch',
    )
    more2.button(
        'Architecture & Design',
        key='ui_dash_design',
        on_click=navigate,
        args=('Design',),
        width='stretch',
    )


# ═════════════════════════════════════════════════════════════════════════
#  PAGE 2 — ANALYZE STOCK (5-step workflow)
# ═════════════════════════════════════════════════════════════════════════

def analyze():
    """Five-step investment analysis workflow."""

    current_step = st.session_state.get('ui_step', 'Onboarding')
    if current_step not in STEPS:
        current_step = 'Onboarding'

    # ── On Step 1 render the full selection UI; on other steps show a compact bar ──
    if current_step == 'Onboarding':
        # Step 1 handles its own case loading inline — no bar, no expander above stepper
        collection, record, error = _load_case_silent()
        if collection is None and error is not None:
            # First visit with no selection yet — that's fine, step_setup handles it
            pass
    else:
        # Steps 2-5: show the analysis bar + minimal change-case expander
        summary_col, picker_col = st.columns([5, 2], gap='medium', vertical_alignment='center')
        with picker_col:
            collection, record, error = choose_case()
        if collection is None:
            st.error('Recorded evidence is unavailable. No replacement decision is shown.')
            st.caption(str(error))
            return
        with summary_col:
            html(style.case_bar(
                record.ticker,
                data.day_label(record.session_date),
                record.horizon_days,
                data.SOURCES[collection.source][0],
                active_policy(collection, record),
            ))

    # ── Step navigator ────────────────────────────────────────────────────
    step = st.radio(
        'Analysis stage',
        STEPS,
        horizontal=True,
        key='ui_step',
        label_visibility='collapsed',
        format_func=lambda s: STEP_LABELS.get(s, s),
    )

    # ── Step content ──────────────────────────────────────────────────────
    st.markdown('<div class="inv-step-wrap">', unsafe_allow_html=True)

    if step == 'Onboarding':
        # Step 1 owns its own data loading
        step_setup()
    else:
        # Steps 2-5 need a valid record
        if collection is None:
            st.warning(
                'Please complete Step 1 — select a stock — before continuing.',
                icon='⚠️',
            )
        else:
            _STEP_VIEWS = {
                'Decision':          step_decision,
                'Evidence':          step_evidence,
                'Risk profile':      step_risk,
                'Explanation check': step_explanation,
            }
            _STEP_VIEWS[step](collection, record)

    st.markdown('</div>', unsafe_allow_html=True)

    # ── Caution caption ───────────────────────────────────────────────────
    _cautions = {
        'Decision':
            'The diagnostic class is not financial advice; confidence does not predict a return.',
        'Evidence':
            'Feature values and SHAP describe model inputs and raw-score effects only.',
        'Risk profile':
            'The profile sets the confidence threshold. It does not change the model direction.',
        'Explanation check':
            'The checker validates template sentence patterns, not arbitrary prose.',
    }
    if step in _cautions:
        st.caption('Note: ' + _cautions[step])

    if step != 'Onboarding' and collection is not None:
        st.caption(
            f'Analysis date: {record.session_date} · '
            f'Horizon: {record.horizon_days} trading sessions · '
            f'Calibrated confidence: {record.confidence:.2%} · '
            'Educational research only · No trades executed.'
        )

    st.divider()

    # ── Back / Next navigation ────────────────────────────────────────────
    index = STEPS.index(step)
    left_col, mid_col, right_col = st.columns([1, 2, 1], vertical_alignment='center')
    if index > 0:
        left_col.button(
            '← Back',
            key='ui_previous',
            on_click=navigate,
            args=('Walkthrough', STEPS[index - 1]),
            width='stretch',
        )
    mid_col.caption(f'Step {index + 1} of {len(STEPS)} — {STEP_LABELS.get(step, step)}')
    if index < len(STEPS) - 1:
        right_col.button(
            'Continue →',
            key='ui_next',
            type='primary',
            on_click=navigate,
            args=('Walkthrough', STEPS[index + 1]),
            width='stretch',
        )
    else:
        right_col.button(
            'Start New Analysis →',
            key='ui_next',
            type='primary',
            on_click=navigate,
            args=('Walkthrough', 'Onboarding'),
            width='stretch',
        )


def _load_case_silent():
    """Load the currently selected case without rendering any widgets.
    Returns (collection, record, error). Used by analyze() on Step 1.
    """
    source = st.session_state.get('ui_source', list(data.SOURCES)[0])
    if source not in data.SOURCES:
        source = list(data.SOURCES)[0]
    try:
        collection = data.load_cases(source)
        sessions   = sorted(collection.records)
        session    = st.session_state.get('ui_session')
        if session not in sessions:
            session = sessions[-1]
        return collection, collection.records[session], None
    except (OSError, KeyError, TypeError, ValueError) as error:
        return None, None, error


# ── Step 1 — Stock Setup ──────────────────────────────────────────────────

def _on_start_analysis():
    """Callback: advance to Step 2 (Decision)."""
    navigate('Walkthrough', 'Decision')


def step_setup():
    """Step 1 — owns its own data loading and renders the full selection UI."""
    html(style.step_header_html(
        1, 5, 'Stock Selection & Analysis Setup',
        'Select Your Stock',
        'Choose a stock and analysis date, then click Analyze to generate your investment assessment.',
    ))

    # ── Stock / experiment selector ───────────────────────────────────────
    sel_left, sel_right = st.columns([1, 1], gap='large')

    with sel_left:
        st.markdown('#### Choose an Experiment')
        source = st.selectbox(
            'Data source',
            list(data.SOURCES),
            format_func=lambda key: data.SOURCES[key][0],
            key='ui_source',
            help='Each source is a pre-recorded experiment from a specific run date and calibration method.',
        )

    # Load collection for the chosen source
    try:
        collection = data.load_cases(source)
    except (OSError, KeyError, TypeError, ValueError) as error:
        st.error('Could not load the selected experiment.')
        st.caption(str(error))
        return

    sessions = sorted(collection.records)
    if st.session_state.get('ui_session') not in sessions:
        st.session_state['ui_session'] = sessions[-1]

    with sel_right:
        st.markdown('#### Choose an Analysis Date')
        st.selectbox(
            'Session date',
            sessions,
            key='ui_session',
            help='Each session date corresponds to one recorded trading-day decision.',
        )

    record = collection.records[st.session_state['ui_session']]

    # ── Stock summary card ────────────────────────────────────────────────
    st.markdown('#### Selected Stock')
    with st.container(border=True, key='inv_card_stock_info'):
        card_cols = st.columns(4)
        card_cols[0].metric('Ticker',        record.ticker)
        card_cols[1].metric('Analysis Date', data.day_label(record.session_date))
        card_cols[2].metric('Horizon',       f'{record.horizon_days} sessions')
        card_cols[3].metric('Model',         record.model_version.split('-')[0].upper())
        st.caption(
            f'Source: {data.SOURCES[source][0]} · '
            f'{len(collection.records)} recorded sessions in this dataset.'
        )

    st.divider()

    # ── Platform info ─────────────────────────────────────────────────────
    info_left, info_right = st.columns([3, 2], gap='large')

    with info_left:
        st.markdown('#### About This Analysis')
        st.write(
            'Investify analyzes historical records using an XGBoost model '
            'with FinBERT news sentiment and 5 technical indicators. '
            'It does not execute trades or connect to a brokerage.'
        )
        st.warning(
            '**Important:** These are historical records. No useful predictive signal '
            'has been established. Do not make investment decisions based on these labels.',
            icon='⚠️',
        )

    with info_right:
        st.markdown('#### Analysis Pipeline')
        html(style.flow([
            ('Decision',       'Recorded outcome, price context, Q&A.',          style.BLUE_WASH,   '#1D4ED8'),
            ('Evidence',       '11 inputs that drove the model score.',           style.GREEN_WASH,  '#15803D'),
            ('Risk Profile',   '18 answers set your confidence threshold.',       style.AMBER_WASH,  '#92400E'),
            ('Research Report','Verified explanation checked against the record.',style.RED_WASH,    '#991B1B'),
        ]))

    st.divider()

    # ── CTA ───────────────────────────────────────────────────────────────
    _, cta_col, _ = st.columns([1, 2, 1])
    cta_col.button(
        f'▶  Analyze {record.ticker} — {data.day_label(record.session_date)}',
        type='primary',
        key='ui_start_analysis',
        on_click=_on_start_analysis,
        width='stretch',
    )
    cta_col.caption(
        'Clicking Analyze loads the recorded decision and advances to the Investment Decision step.'
    )


# ── Step 2 — Investment Decision ─────────────────────────────────────────

def step_decision(collection, record):
    view   = data.policy_view(record, collection.source, st.session_state.get('ui_profile'))
    action = view['action']

    html(style.step_header_html(
        2, 5, 'Investment Decision',
        'Model Assessment',
        'The recorded Buy / Hold / Sell outcome with calibrated confidence, '
        'historical price context, and evidence-backed Q&A.',
    ))

    # ── Decision highlight
    verdict_class = action.lower() if action in ('Buy', 'Hold', 'Sell') else 'observe'
    conf_pct = f'{record.confidence:.1%}'

    dec_left, dec_right = st.columns([1, 2], gap='medium')

    with dec_left:
        with st.container(border=True, key='inv_card_outcome'):
            html(f'<div class="inv-decision-label">Assessment</div>')
            html(
                f'<div class="inv-decision-verdict {verdict_class}">'
                f'{"No Direction (Observe)" if action == "Observe" else action}'
                f'</div>'
            )
            # Mini confidence bar
            html(
                f'<div class="inv-decision-label" style="margin-top:.6rem">Calibrated Confidence</div>'
                f'<div style="font-size:1.5rem;font-weight:800;color:var(--inv-ink)">{conf_pct}</div>'
                f'<div class="inv-confidence-bar">'
                f'<div class="inv-confidence-bar-fill" style="width:{conf_pct}"></div>'
                f'</div>'
            )
            st.caption('Diagnostic class: ' + record.decision)

            # Probability breakdown
            with st.expander('Full probability breakdown'):
                for cls, prob in sorted(
                    record.probabilities.items(), key=lambda x: x[1], reverse=True
                ):
                    pct = prob * 100
                    bar_color = {
                        'Buy': style.GREEN, 'Hold': style.AMBER, 'Sell': style.RED
                    }.get(cls, style.ACCENT)
                    st.markdown(f'**{cls}** — {prob:.1%}')
                    html(
                        f'<div style="height:6px;background:#E2E8F0;border-radius:3px;margin-bottom:.6rem">'
                        f'<div style="width:{pct:.1f}%;height:100%;background:{bar_color};'
                        f'border-radius:3px"></div></div>'
                    )
            st.caption('Educational advisory status: historical research only. No trades executed.')

    with dec_right:
        with st.container(border=True, key='inv_card_gauge'):
            st.metric('Calibrated Probability', conf_pct)
            html(style.gauge(
                record.confidence,
                band=view['band'],
                threshold=view['threshold'],
                allowance=view['allowance'],
                eligible=view['eligible'],
                action=action,
                decision=record.decision,
            ))
            st.caption(
                'Largest recorded class probability — not an expected return '
                'or a suitability guarantee.'
            )

    # Calibration notes
    if collection.source.startswith('temperature_'):
        if record.confidence < .5:
            st.warning(
                'Insufficient predictive confidence: no directional recommendation. '
                'The raw class is shown for diagnosis.',
                icon='⚠️',
            )
    else:
        html(
            '<div class="quiet-note">This preserved isotonic experiment emits Buy throughout. '
            'It is retained as the diagnosed failure, not the active recommendation path.</div>'
        )

    # Price context chart
    price_context(record, key='decision')

    # Decision helper Q&A
    decision_helper(collection, record, view)

    # SHAP top contributions
    context = build_context(record, corpus=collection.source)
    with st.expander('Top model input contributions (TreeSHAP)'):
        top = {c.name for c in record.top_k}
        if top:
            chart(charts.contributions(contribution_rows(context, top), record.decision))
        rows = [
            {
                'Input': {r['feature']: r['label'] for r in context['features']}.get(c.name, c.name),
                'Contribution': round(c.shap_value, 4),
                'Effect': c.direction,
            }
            for c in record.top_k
        ]
        st.dataframe(rows, hide_index=True, width='stretch')
        st.caption(
            'TreeSHAP describes the raw model score. It does not explain an economic '
            'cause or the calibrated probability.'
        )

    # Temperature / calibration diagnostics
    if collection.source.startswith('temperature_'):
        with st.expander('Multiclass calibration details'):
            diagnosis = data.temperature_diagnosis(collection)
            st.write(
                'One positive temperature scales all three margins, preserving the raw class order. '
                'Fitted on 181 earlier calibration outcomes.'
            )
            st.json({
                'temperature': diagnosis['fit']['temperature'],
                'class_counts': diagnosis['temperature']['class_counts'],
                'macro_f1': diagnosis['temperature']['macro_f1'],
                'brier': diagnosis['temperature']['brier'],
            })
            st.caption(
                'The fit reaches the configured upper bound and probabilities approach one-third. '
                'Calibration does not create predictive information.'
            )

    if collection.source in ('fresh_frozen', 'fresh_refit'):
        with st.expander('Why the fresh calibration always chooses Buy'):
            try:
                diagnosis = data.calibration_diagnosis(collection)
                bounds  = diagnosis['calibrator_global_bounds']
                floor   = bounds['Buy']['minimum']
                ceiling = max(bounds[c]['maximum'] for c in ('Hold', 'Sell'))
                st.write(
                    f'The saved Buy map never outputs below {floor:.4f}, while Hold and Sell '
                    f'never output above {ceiling:.4f}. Dividing all three by the same positive '
                    f'total preserves their ranking — Buy always ranks first.'
                )
                st.caption(
                    'These bounds describe map outputs before normalization. '
                    'The result applies to these fresh maps only. Useful prediction remains unestablished.'
                )
            except (OSError, KeyError, TypeError, ValueError) as error:
                st.info('Calibration diagnosis unavailable for this record.')
                st.caption(str(error))


# ── Step 3 — Supporting Evidence ─────────────────────────────────────────

def step_evidence(collection, record):
    html(style.step_header_html(
        3, 5, 'Supporting Evidence',
        'Evidence Behind the Assessment',
        'Explore the 11 input signals — 5 technical and 6 news sentiment — '
        'that drove the model\'s raw score.',
    ))

    context = build_context(record, corpus=collection.source)

    # Price chart with overlays
    price_context(record, key='evidence', overlays=True)

    # SHAP overview chart
    rows = contribution_rows(context)
    if rows:
        with st.container(border=True, key='inv_card_shap'):
            html(style.chart_heading(
                'Signal Contributions to the Model Score',
                f'{len(rows)} inputs with a nonzero contribution, largest first. '
                f'Blue supports {record.decision}; orange opposes it.',
            ))
            chart(charts.contributions(rows, record.decision))
            st.caption(
                'TreeSHAP describes the raw model score for the recorded class. '
                'It is not the calibrated probability and does not prove an economic cause.'
            )

    # Feature inspector
    st.subheader('Inspect an Input Signal')
    family = st.radio(
        'Signal category',
        ['Technical analysis', 'News sentiment'],
        horizontal=True,
        key='ui_family',
    )
    family_rows = [r for r in context['features'] if r['family'].lower() == family.lower()]
    if not family_rows:
        st.info('No feature values available for this category.')
        return
    if st.session_state.get('ui_feature') not in [r['feature'] for r in family_rows]:
        st.session_state['ui_feature'] = family_rows[0]['feature']

    selected = st.selectbox(
        'Select a signal to inspect',
        [r['feature'] for r in family_rows],
        format_func=lambda name: next(r['label'] for r in family_rows if r['feature'] == name),
        key='ui_feature',
    )
    feature = next(r for r in family_rows if r['feature'] == selected)

    with st.container(border=True, key='inv_card_feature'):
        f_left, f_right = st.columns([1, 2], gap='large')
        with f_left:
            st.metric(
                feature['label'],
                f"{feature['value']:.4g}" if feature['value_available'] else 'Missing',
            )
            st.metric('Raw-score contribution', f"{feature['shap_value']:+.4f}")
        with f_right:
            st.markdown('**What this signal means**')
            st.write(feature['meaning'])
            st.caption(
                feature['effect_on_predicted_class'] + ' the recorded ' + record.decision + ' class.'
            )

    st.caption('News features come from headlines. The separate social study is absent from this classifier.')

    with st.expander('All 11 signals — values and definitions'):
        st.dataframe(
            [
                {
                    'Signal': r['label'],
                    'Category': r['family'],
                    'Value': r['value'] if r['value_available'] else None,
                    'Model contribution': r['shap_value'],
                }
                for r in context['features']
            ],
            hide_index=True,
            width='stretch',
        )
        for r in context['features']:
            st.write(f"**{r['label']}:** {r['meaning']}")
        st.caption(context['data_status'])

    with st.expander('Record provenance & raw evidence'):
        st.json({
            'artifact_sha256': collection.sha256,
            'model': record.model_version,
            'seed': record.seed,
            'record': record.to_dict(),
        })


# ── Step 4 — Risk Profile ─────────────────────────────────────────────────

def step_risk(collection, record):
    html(style.step_header_html(
        4, 5, 'Risk Profile',
        'Your Risk Capacity & Tolerance',
        'Complete 18 questions to set a confidence threshold. '
        'Your profile determines how certain the model must be before showing a direction.',
    ))

    st.write(
        'The profile sets a risk allowance **R** and a confidence requirement. '
        'It does not reweight news sentiment or reverse the model direction.'
    )

    # Quick-fill buttons
    btn1, btn2, btn3, _ = st.columns([1, 1, 1, 2], gap='small')
    btn1.button(
        'Cautious example',
        key='ui_cautious',
        on_click=profile_example,
        args=(0,),
        width='stretch',
    )
    btn2.button(
        'Higher tolerance',
        key='ui_tolerant',
        on_click=profile_example,
        args=(2,),
        width='stretch',
    )
    btn3.button(
        'Clear profile',
        key='ui_clear_profile',
        on_click=clear_profile,
        width='stretch',
    )
    if st.session_state.get('ui_profile_kind'):
        st.caption('Loaded: ' + st.session_state['ui_profile_kind'] + ' — fictional demonstration answers.')

    # 18-question form
    with st.expander('Complete the five capacity and thirteen tolerance questions', expanded=False):
        st.caption(
            'Grable-Lytton items are plain-language paraphrases that keep the published '
            'choices and scoring. No unanswered choice is defaulted.'
        )
        with st.form('ui_profile_form'):
            q_cols = st.columns(2)
            labels = {
                'horizon':    'When will you need this money?',
                'buffer':     'Emergency expenses buffer',
                'stability':  'Income stability',
                'dependants': 'Financial dependants',
                'age':        'Age band',
            }
            capacity = {}
            for i, (name, choices) in enumerate(CAPACITY_OPTIONS.items()):
                capacity[name] = q_cols[i % 2].selectbox(
                    labels[name], list(choices), index=None, key='ui_profile_' + name
                )
            answers = []
            for i, (question, options, _) in enumerate(GL_ITEMS):
                answer = st.selectbox(
                    f'{i + 1}. {question}', list(options), index=None, key=f'ui_tolerance_{i}'
                )
                answers.append(options.index(answer) if answer is not None else None)
            if st.form_submit_button('Apply Profile', type='primary'):
                st.session_state['ui_profile_epoch'] = (
                    st.session_state.get('ui_profile_epoch', 0) + 1
                )
                try:
                    st.session_state['ui_profile'] = score_profile(capacity, answers)
                    st.session_state['ui_profile_kind'] = 'User-entered profile'
                except (TypeError, ValueError):
                    st.session_state.pop('ui_profile', None)
                    st.error('Complete all 18 answers. No defaults are assumed.')

    profile = st.session_state.get('ui_profile')

    if profile is None:
        st.info(
            'Select an example profile above or complete all 18 questions to see '
            'how your risk profile affects the confidence policy.',
            icon='ℹ️',
        )
        return

    if getattr(profile, 'version', '') != 'grable-lytton-capacity-policy-v2':
        clear_profile()
        st.info('The profile method changed. Please re-enter the 18 questions.')
        return

    result = apply_risk_policy(
        record, profile, eligible_model=collection.source.startswith('temperature_')
    )
    view = data.policy_view(record, collection.source, profile)

    # Profile result card
    with st.container(border=True, key='inv_card_profile'):
        p_left, p_middle = st.columns([1, 1])
        p_left.metric('Risk Allowance R', f'{profile.score:.3f}')
        p_middle.metric('Profile Assessment', result['profile_action'])
        html(style.gauge(
            record.confidence,
            band=view['band'],
            threshold=view['threshold'],
            allowance=view['allowance'],
            eligible=view['eligible'],
            action=view['action'],
            decision=record.decision,
        ))
        st.caption(
            f'Grable-Lytton total {profile.tolerance_raw}/47 ({profile.tolerance_band}); '
            f'capacity {profile.capacity_tier}; reconciled tier {profile.tier}.'
        )
        st.caption(
            f'Required confidence {result["minimum_confidence"]:.1%}; '
            f'recorded confidence {record.confidence:.1%}; '
            f'model class {record.decision}.'
        )
        st.write(result['reason'])

    st.caption(
        'A higher allowance lowers the confidence requirement. '
        'It never changes Buy to Sell or Sell to Buy. Weak evidence still abstains.'
    )

    with st.expander('Scoring methodology & policy details'):
        st.write(
            'Tolerance = (published item total − 13) / 34. '
            'R = min(capacity, tolerance). '
            'Required confidence = 0.80 − 0.30 × R.'
        )
        st.json(result)
        st.caption(
            'Capacity weights, tier reconciliation and the confidence gate are explicit '
            'project policies. Local wording and suitability have not been independently validated.'
        )


# ── Step 5 — Explanation & Research Report ───────────────────────────────

def _candidate_identity(collection, record, text):
    return (
        collection.identity(record.session_date)
        + ':' + record.data_hashes.get('profile_digest', 'no-profile')
        + ':' + record.data_hashes.get('profile_epoch', '0')
        + ':' + hashlib.sha256(text.encode()).hexdigest()
    )


def _set_candidate(collection, record, fail=False):
    base = render(record, policy_action=active_policy(collection, record))
    st.session_state['ui_candidate_text'] = (
        base.text.replace(f'{record.confidence * 100:.2f}%', '1.00%', 1) if fail
        else base.text
    )
    st.session_state.pop('ui_verification', None)


def step_explanation(collection, record):
    html(style.step_header_html(
        5, 5, 'Research Report & Explanation',
        'Final Investment Research Report',
        'Review the verified explanation, its evidence validation, '
        'and the full research summary for this analysis.',
    ))

    record = replace(
        record,
        data_hashes=dict(
            record.data_hashes,
            profile_epoch=str(st.session_state.get('ui_profile_epoch', 0)),
        ),
    )
    profile = st.session_state.get('ui_profile')

    if getattr(profile, 'version', '') == 'grable-lytton-capacity-policy-v2':
        policy = apply_risk_policy(
            record, profile,
            eligible_model=collection.source.startswith('temperature_'),
        )
        st.caption('Profile outcome: ' + policy['profile_action'] + '.')
        profile_digest = hashlib.sha256(
            json.dumps(profile.to_dict(), sort_keys=True).encode()
        ).hexdigest()
        record = replace(
            record,
            risk_tier=profile.tier,
            data_hashes=dict(record.data_hashes, profile_digest=profile_digest),
        )
    else:
        st.caption(
            'No personal profile is attached. '
            'The record risk tier is experiment metadata. '
            'Complete Step 4 to include your risk profile in the report.'
        )

    record_id = (
        collection.identity(record.session_date)
        + ':' + record.data_hashes.get('profile_digest', 'no-profile')
        + ':' + record.data_hashes.get('profile_epoch', '0')
    )
    if st.session_state.get('ui_candidate_record') != record_id:
        st.session_state['ui_candidate_record'] = record_id
        _set_candidate(collection, record)

    # ── Report summary card ──────────────────────────────────────────────
    view   = data.policy_view(record, collection.source, st.session_state.get('ui_profile'))
    action = view['action']

    html('<div class="inv-report-card">')
    html(f'<div class="inv-report-verdict">Research Assessment: &nbsp;{style.chip(action, large=True, pop=True)}</div>')
    context = build_context(record, corpus=collection.source)
    top_contribs = sorted(record.top_k, key=lambda c: abs(c.shap_value), reverse=True)[:3]
    labels_map   = {r['feature']: r['label'] for r in context['features']}
    top_text     = '; '.join(
        f'{labels_map.get(c.name, c.name)} {c.shap_value:+.4f}' for c in top_contribs
    ) if top_contribs else 'No contributions recorded'
    html(
        f'<div class="inv-report-meta">'
        f'<b>Stock:</b> {record.ticker} &nbsp;|&nbsp; '
        f'<b>Date:</b> {data.day_label(record.session_date)} &nbsp;|&nbsp; '
        f'<b>Horizon:</b> {record.horizon_days} sessions &nbsp;|&nbsp; '
        f'<b>Confidence:</b> {record.confidence:.1%}<br>'
        f'<b>Top contributors:</b> {top_text}'
        f'</div>'
    )
    html('</div>')

    # ── Verification controls ────────────────────────────────────────────
    st.subheader('Explanation Verification')
    st.write(
        'The deterministic explanation below is checked against the exact record facts. '
        'You can inject a deliberate error to see the verifier catch and replace it.'
    )

    ctrl1, ctrl2, _ = st.columns([1, 1, 2], gap='small')
    ctrl1.button(
        'Inject wrong probability',
        key='ui_inject',
        on_click=_set_candidate,
        args=(collection, record, True),
        width='stretch',
    )
    ctrl2.button(
        'Restore correct facts',
        key='ui_restore',
        on_click=_set_candidate,
        args=(collection, record, False),
        width='stretch',
    )

    exp_left, exp_right = st.columns(2, gap='large')

    with exp_left:
        with st.container(border=True, key='inv_card_candidate'):
            st.markdown('**Editable Explanation**')
            text = st.text_area(
                'Explanation text',
                height=300,
                key='ui_candidate_text',
                label_visibility='collapsed',
            )
            st.caption(
                'The structured payload retains the correct record facts. '
                'Editing the displayed text makes any numeric error observable to the verifier.'
            )
            if st.button('Verify Explanation', type='primary', key='ui_verify'):
                try:
                    result = emit(
                        record,
                        candidate=Explanation(
                            text,
                            render(record, policy_action=active_policy(collection, record)).payload,
                        ),
                        strict_prose=True,
                        policy_action=active_policy(collection, record),
                    )
                    st.session_state['ui_verification'] = (
                        _candidate_identity(collection, record, text),
                        result,
                    )
                except (TypeError, ValueError, RuntimeError) as error:
                    st.session_state.pop('ui_verification', None)
                    st.error('Verification failed. No verified output is claimed.')
                    st.caption(str(error))

    with exp_right:
        with st.container(border=True, key='inv_card_checked'):
            st.markdown('**Verification Result**')
            cached = st.session_state.get('ui_verification')
            if not cached or cached[0] != _candidate_identity(collection, record, text):
                st.info(
                    'Click **Verify Explanation** to validate the current text against '
                    'the record facts.',
                    icon='🔍',
                )
            else:
                vresult = cached[1]
                if vresult.replaced_by_template:
                    st.error('**Candidate rejected** — numeric facts do not match the record.')
                    st.success('**Verified fallback emitted** — deterministic template passed its own check.')
                else:
                    st.success('**Candidate accepted** — all verifiable claims match the record.')
                st.text(vresult.text)
                with st.expander('Verification report detail'):
                    report = vresult.rejected_verification or vresult.verification
                    st.dataframe(
                        [
                            {
                                key: (
                                    json.dumps(value, ensure_ascii=False)
                                    if isinstance(value, (dict, list))
                                    else '' if value is None
                                    else str(value)
                                )
                                for key, value in row.items()
                            }
                            for row in report.as_table()
                        ],
                        hide_index=True,
                        width='stretch',
                    )
                    st.json({
                        'numeric_fidelity':        report.numeric_fidelity,
                        'directional_consistency': report.directional_consistency,
                        'claim_recall':            report.claim_recall,
                        'unverifiable_rate':       report.unverifiable_rate,
                    })

    st.caption(
        'Strict checking supports maintained claim patterns and record values. '
        'Arbitrary market prose and human usefulness remain unvalidated.'
    )

    # ── Deterministic guide ──────────────────────────────────────────────
    with st.expander('Complete deterministic indicator guide'):
        st.text(render_guided(record, policy_action=active_policy(collection, record)).text)
        st.caption(
            'Uses maintained feature definitions. '
            'No local language model is configured or called by opening this view.'
        )

    st.caption(
        'A prompted Phi-3-mini explainer with free-prose claim checking comes in Iteration 3 '
        '(FYP-2 mid); QLoRA comparison in Iteration 4 (FYP-2 final).'
    )


# ═════════════════════════════════════════════════════════════════════════
#  PAGE 3 — RESEARCH & FINDINGS
# ═════════════════════════════════════════════════════════════════════════

def research():
    """Research findings + Mid-1 studies in one unified research area."""

    html(style.research_banner(
        'Research & Findings',
        'Iteration 2 results across seven companies · committed receipts · '
        'Mid-1 studies included',
    ))

    research_tab, mid1_tab = st.tabs(['Research Findings', 'Mid-1 Studies'])

    with research_tab:
        _findings_content()

    with mid1_tab:
        _mid1_content()


def _findings_content():
    st.markdown(
        '<p class="inv-lede">Three results, each read from its committed receipt. '
        'Nothing here is recomputed or retrained.</p>',
        unsafe_allow_html=True,
    )
    html(headline_tiles())
    choice = st.radio(
        'Finding',
        FINDINGS,
        horizontal=True,
        key='ui_finding',
        label_visibility='collapsed',
    )
    {'Company audit': audit_view, 'Gate B': gate_view, 'C3 divergence': c3_view}[choice]()
    st.caption(
        'Historical walk-forward study on 2018–2023 data. '
        'These results describe the research, not market performance, and give no advice.'
    )


def _mid1_content():
    choice = st.radio(
        'Research study',
        ['Leakage audit', 'Sentiment comparison', 'Teacher pilot'],
        horizontal=True,
        key='ui_study',
        label_visibility='collapsed',
    )
    try:
        {
            'Leakage audit':        leakage_view,
            'Sentiment comparison': social_view,
            'Teacher pilot':        teacher_view,
        }[choice]()
    except (OSError, KeyError, TypeError, ValueError, RuntimeError) as error:
        st.error('Recorded study evidence unavailable or invalid. No substitute score is shown.')
        st.caption(str(error))


def unavailable(error):
    st.error('Recorded finding unavailable or invalid. No substitute value is shown.')
    st.caption(str(error))


# ── Findings sub-views (unchanged logic) ──────────────────────────────────

def audit_view():
    try:
        audit = data.company_audit()
    except LOAD_ERRORS as error:
        return unavailable(error)
    companies = audit['companies']
    low   = min(companies, key=lambda r: r['lowest_coverage'])
    floor = audit['thresholds']['C1_yearly_coverage_at_least']
    st.subheader(f"Seven-company audit: {len(audit['admitted'])} of {len(companies)} admitted")
    html(
        f'<p class="inv-lede">Every company passed every check. '
        f'The lowest yearly news coverage was {low["lowest_coverage"]:.1%} '
        f'({low["ticker"]}, {low["lowest_year"]}), above the {floor:.0%} floor.</p>'
    )
    with st.container(border=True, key='inv_card_audit'):
        html(style.chart_heading(
            'News Coverage by Company and Year',
            'Share of trading sessions with at least one kept headline. '
            'The outlined cell is each company\'s lowest year.',
        ))
        chart(charts.coverage_heatmap(companies))
    with st.expander('Audit details and thresholds'):
        st.dataframe(
            [
                {
                    'Company': r['ticker'],
                    'Headlines kept': r['headlines'],
                    'Sessions': r['sessions'],
                    'Sessions with news': r['sessions_with_news'],
                    'Lowest coverage': f"{r['lowest_coverage']:.1%} ({r['lowest_year']})",
                    'Longest gap': r['longest_gap'],
                    'Moved by cutoff': r['moved_by_cutoff'],
                    'Admitted': 'Yes' if r['admitted'] else 'No',
                }
                for r in companies
            ],
            hide_index=True,
            width='stretch',
        )
        thresholds = audit['thresholds']
        st.write(
            f"Thresholds fixed before any download (rule commit {audit['rule_commit'][:7]}): "
            f"under {thresholds['T1_midnight_share_below']:.0%} midnight-only timestamps; "
            f"{thresholds['T3_tagged_share']:.0%} symbol tags; "
            f"0 missing and 0 extra sessions; at least "
            f"{thresholds['C1_yearly_coverage_at_least']:.0%} coverage per year; "
            f"longest gap ≤ {thresholds['C2_longest_gap_at_most']} sessions."
        )
        st.caption(f"Receipt: evidence/company_audit_20261115.json, SHA-256 {audit['sha256'][:12]}.")


def gate_view():
    try:
        gate = data.gate_b()
    except LOAD_ERRORS as error:
        return unavailable(error)
    passed  = gate['status'] == 'passed'
    met     = {r['key']: r['met'] for r in gate['conditions']}
    verdict = 'Passed' if passed else 'Not passed'
    st.subheader('Gate B on the seven-company panel: ' + verdict.lower())
    html(
        f'<p class="inv-lede">{style.chip(verdict, "good" if passed else "bad")} '
        f'XGBoost {"beat" if met["B1"] else "did not beat"} the linear rule (B1) '
        f'and the controls {"behaved as required" if gate["b4_met"] else "did not behave as required"} (B4), '
        f'but it {"beat" if met["B2"] else "scored below"} the stratified random guesser (B2) '
        f'and was {"better" if met["B3"] else "worse"} calibrated (B3).</p>'
    )
    tones = {'Met': charts.GOOD, 'Not met': charts.BAD}
    short = {'B1': 'B1 beats linear rule', 'B2': 'B2 beats chance', 'B3': 'B3 better calibrated'}
    rows = [
        {
            'label': f"{short.get(r['key'], r['key'])}|{'met' if r['met'] else 'not met'}",
            'value': r['value'], 'lo': r['lo'], 'hi': r['hi'],
            'tone': 'Met' if r['met'] else 'Not met',
            'detail': f"{r['measure']}: {data.signed(r['value'])} [{data.signed(r['lo'])}, {data.signed(r['hi'])}]",
        }
        for r in gate['conditions']
    ]
    brief = {
        'permuted_1_session': 'Permuted labels, 1 session',
        'permuted_5_session': 'Permuted labels, 5 sessions',
        'canary_5_session':   'Leak canary, 5 sessions',
    }
    controls = [
        {
            'label': f"{brief.get(r['key'], r['name'])}|{r['verdict']}, required {r['required']}",
            'value': r['value'], 'lo': r['lo'], 'hi': r['hi'],
            'tone': 'As required' if r['verdict'] == r['required'] else 'Not as required',
            'detail': f"{r['name']}: {data.signed(r['value'])} [{data.signed(r['lo'])}, {data.signed(r['hi'])}]",
        }
        for r in gate['controls']
    ]
    g_left, g_right = st.columns(2, gap='medium')
    with g_left:
        with st.container(border=True, key='inv_card_gate_conditions'):
            html(style.chart_heading(
                'Conditions B1–B3, Five Sessions',
                'Met only when the whole 95% interval lies above zero.',
            ))
            spread = max(max(abs(r['lo']), abs(r['hi'])) for r in rows) * 1.3
            chart(charts.intervals(
                rows,
                x_title='Difference, 95% interval',
                domain=[-spread, spread],
                tones=tones,
            ))
    with g_right:
        with st.container(border=True, key='inv_card_gate_controls'):
            html(style.chart_heading(
                'B4: Leakage Controls',
                'Shuffled labels must stay at chance; the deliberate leak must be caught.',
            ))
            high  = max(r['hi'] for r in controls)
            ticks = [step / 10 for step in range(0, int(high * 10) + 1)]
            chart(charts.intervals(
                controls,
                x_title='Macro-F1 lift over chance, 95% interval',
                domain=[-0.06, high * 1.12],
                tones={'As required': charts.GOOD, 'Not as required': charts.BAD},
                band=(-0.03, 0.03),
                band_label='Alert threshold ±0.03',
                axis_values=ticks,
                axis_format='+.1f',
            ))
    folds   = gate['folds']
    below   = sum(f['xgboost'] < f['random'] for f in folds)
    headline = gate['headline']
    with st.container(border=True, key='inv_card_gate_folds'):
        html(style.chart_heading(
            'Macro-F1 per Test Block',
            f'XGBoost scored below the random guesser in {below} of {len(folds)} blocks; '
            f'the linear rule ({headline["linear_macro_f1"]:.4f} on average) is lower still, '
            f'which is why B1 is met.',
        ))
        chart(charts.fold_lines(folds))
        st.caption(
            f'Averages: XGBoost {headline["xgboost_macro_f1"]:.4f}, '
            f'linear rule {headline["linear_macro_f1"]:.4f}, '
            f'random {headline["random_macro_f1"]:.4f}. '
            f'{gate["rows"]["5"]:,} rows at five sessions across {len(gate["companies"])} companies.'
        )
    with st.expander('All arms, calibration and per-block detail'):
        st.dataframe(
            [
                {
                    'Condition': r['key'],
                    'Measure': r['measure'],
                    'Value': round(r['value'], 4),
                    '95% interval': f"[{r['lo']:+.4f}, {r['hi']:+.4f}]",
                    'Met': 'Yes' if r['met'] else 'No',
                }
                for r in gate['conditions']
            ] + [
                {
                    'Condition': 'B4',
                    'Measure': r['name'] + ', lift over chance',
                    'Value': round(r['value'], 4),
                    '95% interval': f"[{r['lo']:+.4f}, {r['hi']:+.4f}]",
                    'Met': f"{r['verdict']} (required {r['required']})",
                }
                for r in gate['controls']
            ],
            hide_index=True,
            width='stretch',
        )
        st.caption(
            f"Receipt: evidence/panel_gate_b_20261115_run01.json (run {gate['run_id']}), "
            f"SHA-256 {gate['sha256'][:12]}."
        )


def c3_view():
    try:
        c3 = data.c3_divergence()
    except LOAD_ERRORS as error:
        return unavailable(error)
    primary  = c3['primary']
    no_value = c3['outcome'] == 'no_measurable_value'
    outcome  = 'No measurable value' if no_value else c3['outcome'].replace('_', ' ').capitalize()
    st.subheader('C3 — News vs Reddit Divergence: ' + outcome.lower())
    html(
        f'<p class="inv-lede">{style.chip(outcome, "neutral")} '
        f'Adding Reddit sentiment and its divergence from news changed macro-F1 by '
        f'{data.signed(primary["mean_difference"])} at five sessions (NSD minus N), '
        f'95% interval {data.signed(primary["ci_lo"])} to {data.signed(primary["ci_hi"])}'
        + (', which includes zero.' if primary['ci_lo'] <= 0 <= primary['ci_hi'] else '.')
        + '</p>'
    )
    rows = []
    for arm in c3['arms']:
        if arm['lo'] is None:
            label  = f"{arm['arm']}, reference|macro-F1 {arm['macro_f1']:.4f}"
            detail = f"{arm['meaning']}: reference arm, macro-F1 {arm['macro_f1']:.4f}"
            tone   = 'Reference arm'
        else:
            label  = f"{arm['arm']}" + (', primary test' if arm['primary'] else '') + f"|macro-F1 {arm['macro_f1']:.4f}"
            detail = f"{arm['meaning']}: {data.signed(arm['value'])} [{data.signed(arm['lo'])}, {data.signed(arm['hi'])}]"
            tone   = 'Primary test' if arm['primary'] else 'Other arms'
        rows.append({'label': label, 'value': arm['value'],
                     'lo': arm['lo'], 'hi': arm['hi'], 'tone': tone, 'detail': detail})
    spread  = max(max(abs(r['lo']), abs(r['hi'])) for r in rows if r['lo'] is not None) * 1.3
    c3_left, c3_right = st.columns([3, 2], gap='medium')
    with c3_left:
        with st.container(border=True, key='inv_card_c3'):
            html(style.chart_heading(
                'Each Arm Against N — Five Sessions',
                'Difference in macro-F1 from the news-and-technical arm N, with 95% intervals.',
            ))
            chart(charts.intervals(
                rows,
                x_title='Macro-F1 difference from N',
                domain=[-spread, spread],
                axis_format='+.3f',
                tones={
                    'Reference arm': style.MUTED,
                    'Primary test':  style.BLUE,
                    'Other arms':    charts.QUIET,
                },
            ))
    with c3_right:
        subreddits = list(c3['mentions_by_subreddit'])
        html(style.tiles([
            ('Company mentions', f"{c3['mentions']:,}",
             'Reddit titles matched to the seven companies.', style.PURPLE, ''),
            ('Test rows with social value', f"{c3['coverage']['5']:.1%}",
             'Five-session rows; rule needed ≥20%.', style.BLUE, ''),
            ('Subreddits', str(len(subreddits)),
             'r/' + ', r/'.join(subreddits) + '.', style.GREEN, ''),
        ]))
    with st.expander('Arms, tests and social data'):
        st.dataframe(
            [
                {
                    'Arm': arm['arm'],
                    'Inputs': arm['meaning'],
                    'Macro-F1 (5 sessions)': round(arm['macro_f1'], 4),
                    'Calibrated Brier (5 sessions)': round(arm['brier'], 4),
                }
                for arm in c3['arms']
            ],
            hide_index=True,
            width='stretch',
        )
        st.caption(
            f"Receipt: evidence/c3_divergence_20261129_run01.json (run {c3['run_id']}), "
            f"SHA-256 {c3['sha256'][:12]}."
        )


# ── Mid-1 study views (unchanged logic) ───────────────────────────────────

def leakage_view():
    html(style.eyebrow('Mid-1 · NVDA only · 12 October run'))
    st.header('Leakage Audit: The Deliberate Leak Fires')
    payload, primary = data.leakage_results()
    clean, canary = primary['A_CLEAN'], primary['D_CENTRED']
    cols = st.columns(3)
    cols[0].metric('Clean macro-F1',    f"{clean['macro_f1']:.4f}")
    cols[1].metric('Random comparator', f"{clean['chance']:.4f}")
    cols[2].metric('Canary lift',       f"{canary['lift']:+.4f}")
    st.write(
        'The centred-window control deliberately looks into the future. '
        'The clean five-session arm scores below its random comparator.'
    )
    st.dataframe(
        [
            {'Arm': 'Clean', 'Lift': clean['lift'],
             'CI lower': clean['ci_lo'], 'CI upper': clean['ci_hi'], 'Verdict': clean['verdict']},
            {'Arm': 'Deliberate centred leak', 'Lift': canary['lift'],
             'CI lower': canary['ci_lo'], 'CI upper': canary['ci_hi'], 'Verdict': canary['verdict']},
        ],
        hide_index=True,
        width='stretch',
    )
    st.caption(
        'Recorded 12 October experiment, six expanding folds. '
        'Revision-conservative timestamps do not prove historical vendor availability. '
        'The seven-company result is under Research Findings.'
    )
    with st.expander('All arms, both horizons and recorded chart'):
        st.dataframe(payload['results'], hide_index=True, width='stretch')
        st.image(str(data.FRESH / 'harness_alpaca/arms_lift_alpaca.png'))
    with st.expander('Live labelled feature-level failure check'):
        st.caption('Synthetic fixtures only. Checks causality functions without training a model.')
        if st.button('Run feature boundary checks', key='ui_feature_check'):
            from investify.features.causality_audit import run_audit
            result = run_audit()
            if result['all_checks_passed']:
                st.success(
                    f"{result['checks_passed']}/{len(result['checks'])} checks passed; "
                    f"{result['deliberate_mutations_detected']} deliberately centred mutations detected."
                )
            else:
                st.error('A feature boundary check failed.')
            st.dataframe(result['checks'], hide_index=True, width='stretch')


def social_view():
    html(style.eyebrow('Mid-1 · MSFT posts · 13 October study'))
    st.header('Sentiment Model Comparison on the Same Posts')
    benchmark, usable, result = data.social_comparison()
    st.caption(
        f"{len(benchmark['posts'])} acquired MSFT posts, "
        f"{len(usable)} usable reference labels, "
        f"{result['heldout_posts']} held out."
    )
    if not result['comparison_ready']:
        st.warning('Paired comparison unavailable. Failed/missing outputs are not neutral predictions.')
        return
    rows = [
        {
            'Candidate': 'CryptoBERT' if c['model_id'] == 'ElKulako/cryptobert' else 'Cardiff',
            'Macro-F1 agreement': c['quality_metrics']['macro_f1'],
            'Coverage': f"{c['completed_posts']}/{result['heldout_posts']}",
            'Errors': c['error_posts'],
        }
        for c in result['results']
    ]
    st.dataframe(rows, hide_index=True, width='stretch')
    st.bar_chart(pd.DataFrame(rows), x='Candidate', y='Macro-F1 agreement',
                 color=style.BLUE, height=230)
    st.warning(
        'Reference-label agreement from a single labeling pass. '
        'Independent validation is unmeasured; only two held-out references are negative.'
    )
    st.write('Cardiff leads this exploratory comparison and is the model C3 used for Reddit titles in Iteration 2.')
    with st.expander('Original identities, receipts and limits'):
        st.json(result)
        st.download_button(
            'Download recorded comparison',
            json.dumps(result, indent=2),
            file_name='recorded_social_comparison.json',
            mime='application/json',
            key='ui_social_download',
        )


def teacher_view():
    from app.tabs.teacher_study import load_study
    html(style.eyebrow('Mid-1 · explanation dataset pilot'))
    st.header('Teacher Construction Pilot')
    plan, result, prose, exports = load_study()
    st.write(
        f"{result['accepted']} accepted examples: four training and two validation. "
        'Phi-3-mini remains untrained.'
    )
    selected = st.selectbox(
        'Archived example',
        [r['record_id'] for r in result['outcomes']],
        key='ui_teacher_record',
    )
    st.text(prose[selected])
    st.caption('Actual assistant-written controlled prose, checked against archived records.')
    with st.expander('Verification and training exports'):
        st.dataframe(
            [{'record': r['record_id'], 'split': r['split'], 'status': r['status']}
             for r in result['outcomes']],
            hide_index=True,
            width='stretch',
        )
        for split in ('train', 'validation'):
            st.download_button(
                f'Download {split} examples',
                exports[split],
                file_name=f'teacher_{split}.jsonl',
                key='ui_teacher_' + split,
            )
    st.warning(
        'All source decisions are Buy. '
        'Student-training efficacy and human understanding remain unmeasured.'
    )


# ═════════════════════════════════════════════════════════════════════════
#  PAGE 4 — ABOUT INVESTIFY
# ═════════════════════════════════════════════════════════════════════════

def about():
    """Architecture, design docs, and platform information."""

    html(style.research_banner(
        'About Investify',
        'AI-powered stock research platform',
    ))

    about_tab, design_tab = st.tabs(['Platform Overview', 'Architecture & Design'])

    with about_tab:
        _about_platform()

    with design_tab:
        _design_content()


def _about_platform():
    st.markdown('## What is Investify?')
    st.write(
        'Investify is an AI-powered stock research platform that analyzes historical market '
        'data using XGBoost with FinBERT news sentiment and technical indicators. '
        'It provides Buy, Hold, and Sell assessments with calibrated confidence scores, '
        'TreeSHAP explainability, an 18-question risk profiling system, and a '
        'deterministic explanation verifier.'
    )

    st.markdown('## Key Capabilities')
    cap1, cap2, cap3 = st.columns(3, gap='medium')
    with cap1:
        with st.container(border=True, key='inv_card_cap1'):
            st.markdown('**📊 Market Analysis**')
            st.write(
                '5 technical indicators + 6 FinBERT news sentiment signals = '
                '11 total model inputs per trading session.'
            )
    with cap2:
        with st.container(border=True, key='inv_card_cap2'):
            st.markdown('**🔍 Explainability**')
            st.write(
                'TreeSHAP contributions for every decision, plus a deterministic '
                'explanation checked against the exact record facts.'
            )
    with cap3:
        with st.container(border=True, key='inv_card_cap3'):
            st.markdown('**⚖️ Risk Profiling**')
            st.write(
                '18-question Grable-Lytton risk profile sets a personalized confidence '
                'threshold that gates whether a direction is shown.'
            )

    st.markdown('## Important Disclaimers')
    st.warning(
        '**Educational Use Only.** Investify is a research prototype. '
        'It does not execute trades, connect to a brokerage, or provide financial advice. '
        'No useful predictive signal has been established. '
        'The model currently emits Buy for all evaluation records due to a diagnosed '
        'isotonic calibration collapse, which is disclosed explicitly in every view.',
        icon='⚠️',
    )

    st.markdown('## Data & Models')
    st.write(
        'All model outputs are pre-recorded from experiments run on 2018–2023 NVDA data. '
        'Price data comes from split-adjusted daily Alpaca bars. '
        'News sentiment uses FinBERT on Alpaca/Benzinga and FNSPID headlines. '
        'No live data is fetched during a session.'
    )

    st.markdown('## Technology Stack')
    tech1, tech2 = st.columns(2, gap='medium')
    with tech1:
        st.markdown(
            '**ML & Data**\n'
            '- XGBoost 2.0+ for classification\n'
            '- FinBERT for news sentiment\n'
            '- SHAP 0.45+ for explainability\n'
            '- scikit-learn for calibration\n'
            '- pandas + NumPy for data processing\n'
            '- Altair for interactive charts'
        )
    with tech2:
        st.markdown(
            '**Platform**\n'
            '- Streamlit 1.63+ for the UI\n'
            '- FastAPI for the research service layer\n'
            '- PyArrow + Parquet for price storage\n'
            '- SHA-256 binding for evidence integrity\n'
            '- Deterministic verifier for explanation checking\n'
            '- Grable-Lytton risk profiling (18 questions)'
        )


def _design_content():
    html(style.eyebrow('Architecture · Requirements · Code'))
    st.header('Design Connected to the Code')
    st.write(
        'The live UI reads recorded evidence and calls the same context, profile and '
        'verification modules used in the tests.'
    )
    if (ASSETS / 'components.svg').exists():
        st.image(str(ASSETS / 'components.svg'))
    with st.expander('Domain model'):
        if (ASSETS / 'domain.svg').exists():
            st.image(str(ASSETS / 'domain.svg'))
    with st.expander('Core code walkthrough'):
        st.markdown(
            '- `decision_record.py`: validates probability, feature and attribution invariants.\n'
            '- `explain/context.py`: exposes maintained feature meanings and missing-data limits.\n'
            '- `explain/verifier.py`: checks displayed claims and JSON independently.\n'
            '- `explain/pipeline.py`: retains rejection and verifies fallback.\n'
            '- `risk_profile_gl.py`: scores five capacity and thirteen tolerance answers; '
            'applies a separate confidence requirement.\n'
            '- `multiclass_calibration.py`: fits one temperature on available earlier outcomes.\n'
            '- `panel/`: Iteration 2 seven-company audit, actual-close news cutoff, panel harness, '
            'Gate B and the C3 ablation.\n'
            '- `service/`: the FastAPI research service with access control, rate limits and '
            'security headers.'
        )
    if (ASSETS / 'dataflow.svg').exists():
        with st.expander('Data flow'):
            st.image(str(ASSETS / 'dataflow.svg'))
    if (ASSETS / 'pipeline.svg').exists():
        with st.expander('Pipeline'):
            st.image(str(ASSETS / 'pipeline.svg'))
    st.caption('The report explains the architecture decisions and remaining integrations.')


# ═════════════════════════════════════════════════════════════════════════
#  LEGACY COMPATIBILITY — keep old page names working
#  (navigate() still writes 'ui_page' with the old keys)
# ═════════════════════════════════════════════════════════════════════════

def overview():
    """Legacy alias → dashboard."""
    dashboard()


def walkthrough():
    """Legacy alias → analyze."""
    analyze()


def findings():
    """Legacy alias → research findings tab."""
    _findings_content()


def experiments():
    """Legacy alias → mid-1 studies."""
    _mid1_content()


def design():
    """Legacy alias → about/design."""
    _design_content()
