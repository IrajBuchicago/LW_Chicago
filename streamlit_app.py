# streamlit_app.py
# Chicago Living Wage Dashboard — Streamlit edition (v2, HTML-parity styling)
# -------------------------------------------------
# Deploy on Streamlit Community Cloud:
#   1. Put this file + requirements.txt in a GitHub repo.
#   2. share.streamlit.io -> "New app" -> point at the repo, main branch, main file = streamlit_app.py.
#   3. Click Deploy.
#
# Run locally:
#   pip install -r requirements.txt
#   streamlit run streamlit_app.py
#
# Every MIT value below is either directly printed in the MIT Living Wage Calculator
# table for Cook County, IL (Feb 15, 2026 update) or derived from the MIT
# "Required annual income" + "Taxes" rows divided by (2 earners × 2080 hrs).
# No fabricated figures.

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

# =========================== Constants ===========================
CHICAGO_MIN = 16.60
FT_HOURS    = 2080
MW_ANNUAL   = CHICAGO_MIN * FT_HOURS
MW_MONTHLY  = MW_ANNUAL / 12

# =========================== MIT Cook County — all 12 household types =====================
HH_ROWS = [
    dict(key="1a0k",   label="1 adult, 0 children",                  hourly=25.44, earners=1, has_full_breakdown=True),
    dict(key="1a1k",   label="1 adult, 1 child",                     hourly=42.48, earners=1, has_full_breakdown=False),
    dict(key="1a2k",   label="1 adult, 2 children",                  hourly=54.70, earners=1, has_full_breakdown=False),
    dict(key="1a3k",   label="1 adult, 3 children",                  hourly=65.44, earners=1, has_full_breakdown=False),
    dict(key="2a1w0k", label="2 adults (1 working), 0 children",     hourly=34.28, earners=1, has_full_breakdown=False),
    dict(key="2a1w1k", label="2 adults (1 working), 1 child",        hourly=39.92, earners=1, has_full_breakdown=False),
    dict(key="2a1w2k", label="2 adults (1 working), 2 children",     hourly=42.65, earners=1, has_full_breakdown=False),
    dict(key="2a1w3k", label="2 adults (1 working), 3 children",     hourly=49.51, earners=1, has_full_breakdown=False),
    dict(key="2a2w0k", label="2 adults (both working), 0 children",  hourly=17.14, earners=2, has_full_breakdown=False),
    dict(key="2a2w1k", label="2 adults (both working), 1 child",     hourly=24.15, earners=2, has_full_breakdown=False),
    dict(key="2a2w2k", label="2 adults (both working), 2 children",  hourly=29.12, earners=2, has_full_breakdown=False),
    dict(key="2a2w3k", label="2 adults (both working), 3 children",  hourly=33.98, earners=2, has_full_breakdown=False),
]

BUDGET_1A = [
    {"cat": "Housing (rent + utilities)",     "monthly": 1450, "annual": 17405},
    {"cat": "Transportation",                 "monthly":  601, "annual":  7211},
    {"cat": "Taxes (federal + state + FICA)", "monthly":  856, "annual": 10269},
    {"cat": "Food",                           "monthly":  393, "annual":  4720},
    {"cat": "Other necessities",              "monthly":  379, "annual":  4549},
    {"cat": "Medical",                        "monthly":  300, "annual":  3594},
    {"cat": "Civic engagement",               "monthly":  279, "annual":  3347},
    {"cat": "Internet + mobile",              "monthly":  152, "annual":  1820},
]

NEIGHBORHOODS = [
    {"name": "Riverdale",           "rate": 51.0, "src": "IP Institute / ACS 2019-2023"},
    {"name": "Fuller Park",         "rate": 48.8, "src": "IP Institute / ACS 2019-2023"},
    {"name": "Washington Park",     "rate": 46.9, "src": "IP Institute / ACS 2019-2023"},
    {"name": "East Garfield Park",  "rate": 45.5, "src": "IP Institute / ACS 2019-2023"},
    {"name": "Englewood",           "rate": 40.0, "src": "IP Institute / ACS 2019-2023"},
    {"name": "North Lawndale",      "rate": 38.6, "src": "IP Institute / ACS 2019-2023"},
    {"name": "Oakland",             "rate": 38.1, "src": "IP Institute / ACS 2019-2023"},
    {"name": "West Garfield Park",  "rate": 31.6, "src": "IP Institute / ACS 2019-2023"},
    {"name": "West Englewood",      "rate": 31.3, "src": "IP Institute / ACS 2019-2023"},
    {"name": "Woodlawn",            "rate": 28.3, "src": "IP Institute / ACS 2019-2023"},
    {"name": "Rogers Park (ref.)",  "rate": 22.7, "src": "Chicago Data Portal / ACS 2019-2023"},
    {"name": "Lincoln Park (ref.)", "rate":  8.5, "src": "CMAP / ACS 2019-2023"},
]

def d(v):  return f"${v:,.0f}"
def d2(v): return f"${v:,.2f}"
def nbh_color(rate):
    if rate >= 40: return "#a3342a"
    if rate >= 30: return "#d35400"
    if rate >= 20: return "#c9a227"
    return "#2e8b57"

# =========================== Page config ===========================
st.set_page_config(
    page_title="Minimum Wage vs. Cost of Living — Chicago",
    page_icon="💰",
    layout="wide",
)

# =========================== Custom CSS (parity with HTML dashboard) ===========================
st.markdown("""
<style>
  /* Hide Streamlit chrome that clutters a polished dashboard */
  #MainMenu { visibility: hidden; }
  footer { visibility: hidden; }
  header[data-testid="stHeader"] { background: transparent; }

  .block-container { padding-top: 1.4rem; padding-bottom: 2.5rem; max-width: 1400px; }

  /* Dark blue title banner */
  .title-banner { background:#1f3a5f; color:#fff; padding:24px 28px; border-radius:12px; margin-bottom:18px; }
  .title-banner h1 { margin:0 0 6px 0; font-weight:600; font-size:26px; color:#fff; }
  .title-banner p  { margin:0; opacity:0.88; font-size:14px; max-width:1000px; }

  /* KPI cards — match HTML dashboard */
  .kpi-row { display:grid; grid-template-columns: repeat(5, 1fr); gap:12px; margin-bottom:18px; }
  @media (max-width: 1100px) { .kpi-row { grid-template-columns: repeat(2, 1fr); } }
  .kpi { background:#fff; border:1px solid #e5e7eb; border-radius:10px; padding:14px 16px; }
  .kpi .klabel { font-size:11px; color:#5b6370; text-transform:uppercase; letter-spacing:0.04em; line-height:1.35; min-height:30px; }
  .kpi .kvalue { font-size:24px; font-weight:700; margin-top:6px; color:#1f3a5f; line-height:1.1; font-variant-numeric: tabular-nums; }
  .kpi .kvalue.warn { color:#c0392b; }
  .kpi .ksub   { font-size:11px; color:#5b6370; margin-top:4px; line-height:1.4; }

  /* Household selector bar */
  .hh-bar { background:#fff; border:1px solid #e5e7eb; border-radius:10px; padding:14px 18px; margin-bottom:18px; }
  .hh-note { font-size:12px; color:#5b6370; padding-top:4px; }

  /* Pillars */
  .pillar { border:1px solid #e5e7eb; border-radius:10px; padding:16px; height:100%; }
  .pillar.mw  { background:#fff5f4; border-left:6px solid #c0392b; }
  .pillar.col { background:#fff9e6; border-left:6px solid #c9a227; }
  .pillar.lw  { background:#e6f5ec; border-left:6px solid #2e8b57; }
  .pillar .ptag  { font-size:11px; text-transform:uppercase; letter-spacing:0.05em; color:#5b6370; font-weight:600; }
  .pillar .ptitle{ font-size:14px; color:#111; margin-top:4px; font-weight:600; }
  .pillar .pbig  { font-size:32px; font-weight:700; margin-top:8px; letter-spacing:-0.02em; line-height:1; font-variant-numeric: tabular-nums; }
  .pillar.mw .pbig  { color:#c0392b; }
  .pillar.col .pbig { color:#8a6d08; }
  .pillar.lw .pbig  { color:#2e8b57; }
  .pillar .psub  { font-size:12px; color:#5b6370; margin-top:6px; line-height:1.5; }
  .pillar .prow  { font-size:12px; color:#111; margin-top:10px; padding-top:10px; border-top:1px dashed #e5e7eb; }
  .pillar .unit  { font-size:14px; color:#5b6370; font-weight:500; }

  /* Verdict */
  .verdict { background:#fbe6e6; border-left:5px solid #c0392b; padding:12px 14px; border-radius:6px; font-size:13px; color:#701a14; margin-top:4px; }

  .srcnote { font-size:11px; color:#5b6370; line-height:1.5; margin-top:8px; }
  .nobreak { padding:14px; border:1px dashed #e5e7eb; border-radius:6px; background:#fafbfc; font-size:13px; color:#5b6370; }

  /* Section headers a touch tighter */
  h2, h3 { color:#1f3a5f !important; }
  h2 { margin-top: 8px !important; }
</style>
""", unsafe_allow_html=True)

# =========================== Header ===========================
st.markdown("""
<div class="title-banner">
  <h1>Minimum Wage vs. Cost of Living — Chicago</h1>
  <p>Can a worker afford Chicago on the minimum wage? This dashboard compares a full-time paycheck at Chicago's $16.60/hr minimum to what the MIT Living Wage Calculator says a household actually needs in Cook County, IL (updated February 15, 2026). Pick a household below — single adult is the default. April 2026.</p>
</div>
""", unsafe_allow_html=True)

# =========================== Household selector ===========================
st.markdown('<div class="hh-bar">', unsafe_allow_html=True)
sel_col, note_col = st.columns([2, 3])
with sel_col:
    labels = [f'{h["label"]} — ${h["hourly"]:.2f}/hr' for h in HH_ROWS]
    idx = st.selectbox(
        "Household type",
        range(len(HH_ROWS)),
        format_func=lambda i: labels[i],
        index=0,
        label_visibility="visible",
    )
    H = HH_ROWS[idx]
with note_col:
    st.markdown(
        '<div class="hh-note">Hourly rate shown per earner. Figures from MIT Living Wage Calculator, Cook County, IL '
        '(Feb 15, 2026 update). No fabrication — every value matches the MIT table.</div>',
        unsafe_allow_html=True,
    )
st.markdown('</div>', unsafe_allow_html=True)

# Derived values
lw_hourly       = H["hourly"]
earners         = H["earners"]
hh_annual       = lw_hourly * FT_HOURS * earners
per_earner_ann  = hh_annual / earners
per_earner_mo   = per_earner_ann / 12
gap_hourly      = lw_hourly - CHICAGO_MIN
gap_annual      = gap_hourly * FT_HOURS
gap_monthly     = per_earner_mo - MW_MONTHLY
pct_cov         = (MW_MONTHLY / per_earner_mo) * 100
pct_raise       = (gap_hourly / CHICAGO_MIN) * 100

# =========================== KPI strip (custom HTML, no st.metric) ===========================
kpi_html = f"""
<div class="kpi-row">
  <div class="kpi">
    <div class="klabel">Chicago minimum wage (4+ employer)</div>
    <div class="kvalue">$16.60/hr</div>
    <div class="ksub">$34,528/yr full-time · Chicago OLS, Jul 2025</div>
  </div>
  <div class="kpi">
    <div class="klabel">MIT living wage — {H['label']}</div>
    <div class="kvalue">${lw_hourly:,.2f}/hr</div>
    <div class="ksub">{d(hh_annual)}/yr household · livingwage.mit.edu, Apr 2026</div>
  </div>
  <div class="kpi">
    <div class="klabel">Annual shortfall per earner</div>
    <div class="kvalue warn">{'−' if gap_annual >= 0 else '+'}{d(abs(gap_annual))}</div>
    <div class="ksub">Chicago min wage − MIT living wage (per earner, FT)</div>
  </div>
  <div class="kpi">
    <div class="klabel">Cook Co. HHs below ALICE / poverty</div>
    <div class="kvalue">35%</div>
    <div class="ksub">United Way 2024 ALICE (2022 data)</div>
  </div>
  <div class="kpi">
    <div class="klabel">Highest community-area poverty rate</div>
    <div class="kvalue">51.0%</div>
    <div class="ksub">Riverdale (Chicago CA #54) · Illinois Policy Inst. / ACS 2019-2023</div>
  </div>
</div>
"""
st.markdown(kpi_html, unsafe_allow_html=True)

# =========================== Three-pillar comparison ===========================
st.markdown(f"### 1. Minimum wage vs. cost of living vs. living wage — {H['label']}")
st.markdown(
    "<div style='font-size:13px;color:#5b6370;margin-bottom:16px'>"
    "Three numbers tell the story: <strong>what a full-time minimum-wage paycheck puts in a worker's pocket</strong>, "
    "<strong>what Cook County actually costs this household each month (per earner)</strong>, and "
    "<strong>the hourly wage per earner that would cover it</strong>. Full-time = 2,080 hrs/yr."
    "</div>",
    unsafe_allow_html=True,
)

p1, p2, p3 = st.columns(3)
p1.markdown(
    f"""<div class="pillar mw">
      <div class="ptag">What workers earn</div>
      <div class="ptitle">Minimum-wage paycheck (per earner)</div>
      <div class="pbig">{d(MW_MONTHLY)}<span class="unit"> /mo</span></div>
      <div class="psub">Gross earnings of one full-time worker at Chicago's $16.60/hr floor (40 hrs/wk × 52 wks ÷ 12).</div>
      <div class="prow">Hourly: <strong>$16.60</strong> · Annual: <strong>{d(MW_ANNUAL)}</strong></div>
    </div>""",
    unsafe_allow_html=True,
)
p2_sub = (
    f"MIT's Cook County basic-needs budget for {H['label']}. Shown per earner (household ÷ 2 working adults) so it's directly comparable to one worker's paycheck."
    if earners == 2 else
    f"MIT's Cook County basic-needs budget for {H['label']}, plus federal + state + FICA on the wage needed to net it."
)
p2.markdown(
    f"""<div class="pillar col">
      <div class="ptag">What Chicago costs</div>
      <div class="ptitle">Monthly cost of living (per earner)</div>
      <div class="pbig">{d(per_earner_mo)}<span class="unit"> /mo</span></div>
      <div class="psub">{p2_sub}</div>
      <div class="prow">Per earner: <strong>{d(per_earner_ann)}</strong> · Household: <strong>{d(hh_annual)}</strong></div>
    </div>""",
    unsafe_allow_html=True,
)
p3.markdown(
    f"""<div class="pillar lw">
      <div class="ptag">What would cover it</div>
      <div class="ptitle">Living wage required (per earner)</div>
      <div class="pbig">${lw_hourly:,.2f}<span class="unit"> /hr</span></div>
      <div class="psub">MIT's Cook County rate for this household — the hourly wage per working adult that, at full-time hours and after taxes, nets the cost above.</div>
      <div class="prow">Raise over minimum: <strong style="color:#2e8b57">+${gap_hourly:,.2f}/hr (+{pct_raise:.0f}%)</strong></div>
    </div>""",
    unsafe_allow_html=True,
)

# =========================== Gap bar ===========================
st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
st.markdown("#### How far the paycheck falls short — per earner, on one scale")
gap_fig = go.Figure()
gap_fig.add_trace(go.Bar(
    y=["Minimum-wage paycheck", "Per-earner cost share", "Living-wage paycheck"],
    x=[MW_MONTHLY, per_earner_mo, per_earner_mo],
    orientation="h",
    marker_color=["#c0392b", "#c9a227", "#2e8b57"],
    text=[f"${MW_MONTHLY:,.0f}/mo", f"${per_earner_mo:,.0f}/mo", f"${per_earner_mo:,.0f}/mo"],
    textposition="inside", insidetextanchor="end",
    textfont=dict(color="white", size=13),
    hovertemplate="%{y}: %{x:$,.0f}/mo<extra></extra>",
    showlegend=False,
))
gap_fig.update_layout(
    height=200, margin=dict(l=10, r=10, t=10, b=10),
    xaxis_title=None, yaxis=dict(autorange="reversed"),
    xaxis=dict(tickprefix="$", tickformat=","),
    plot_bgcolor="#fafbfc", paper_bgcolor="rgba(0,0,0,0)",
)
st.plotly_chart(gap_fig, use_container_width=True)
st.caption(
    f"Bars on the same scale. The MW paycheck covers {pct_cov:.0f}% of the per-earner cost share for {H['label']} in Cook County."
    + (" Per-earner cost share = MIT household monthly ÷ 2 working adults." if earners == 2 else "")
)

# =========================== Cost detail + verdict ===========================
left, right = st.columns(2)

with left:
    st.markdown(f"#### Where the cost of living comes from · {H['label']}")
    if H["has_full_breakdown"]:
        df = pd.DataFrame(BUDGET_1A)
        df["% of MW paycheck"] = (df["monthly"] / MW_MONTHLY * 100).round(0).astype(int).astype(str) + "%"
        df = df.rename(columns={"cat": "Component", "monthly": "$ / month", "annual": "$ / year"})
        df["$ / month"] = df["$ / month"].apply(d)
        df["$ / year"]  = df["$ / year"].apply(d)
        st.dataframe(df[["Component", "$ / month", "$ / year", "% of MW paycheck"]], hide_index=True, use_container_width=True)
        totals = pd.DataFrame([
            {"Component": "Total monthly cost of living (MIT)", "$ / month": d(per_earner_mo), "$ / year": d(per_earner_ann), "% of MW paycheck": f"{(per_earner_mo/MW_MONTHLY*100):.0f}%"},
            {"Component": "Minimum-wage monthly shortfall",     "$ / month": f"{'-' if gap_monthly>=0 else '+'}{d(abs(gap_monthly))}", "$ / year": f"{'-' if gap_annual>=0 else '+'}{d(abs(gap_annual))}", "% of MW paycheck": "—"},
        ])
        st.dataframe(totals, hide_index=True, use_container_width=True)
        st.markdown(
            "<div class='srcnote'>MIT Living Wage Calculator, Cook County, IL (Feb 15, 2026 update). "
            "Annual: Food $4,720 · Medical $3,594 · Housing $17,405 · Transportation $7,211 · Civic $3,347 · Internet &amp; Mobile $1,820 · Other $4,549 · Required pre-tax income $42,646. "
            "Taxes = $52,915 living-wage annual − $42,646 pre-tax budget = $10,269/yr = $856/mo.</div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"""<div class="nobreak">
            <strong style="color:#111">Per-category breakdown not shown for this household.</strong><br/>
            Only the single-adult column is displayed in full category detail. For {H['label']}, the dashboard reports MIT's total
            (housing, food, transportation, medical, civic, internet, other necessities, child care, taxes) in aggregate —
            see the <a href="https://livingwage.mit.edu/counties/17031" target="_blank">MIT table for Cook County</a> for the full per-category breakdown.<br/><br/>
            <strong>Household totals:</strong> ${lw_hourly:,.2f}/hr per earner · {d(hh_annual)}/yr household · {d(hh_annual/12)}/mo household.
            </div>""",
            unsafe_allow_html=True,
        )

with right:
    st.markdown("#### The bottom line")
    st.markdown(
        f"""<div class="verdict">
        <strong>The minimum-wage paycheck covers {pct_cov:.0f}% of the per-earner cost of living for {H['label']} in Cook County.</strong>
        A full-time minimum-wage worker is short {d(gap_monthly)} every month — {d(gap_annual)} a year — relative to MIT's basic-needs budget for this household.
        Closing the gap requires a ${gap_hourly:,.2f}/hr raise per worker, to the ${lw_hourly:,.2f}/hr living wage.
        Without that raise, workers absorb the gap through overtime, second jobs, public benefits (SNAP, Medicaid, housing assistance), co-earners, or unmet needs.
        </div>""",
        unsafe_allow_html=True,
    )
    split_fig = go.Figure(go.Bar(
        x=["MW paycheck", "Per-earner cost", "Living-wage paycheck"],
        y=[MW_MONTHLY, per_earner_mo, per_earner_mo],
        marker_color=["#c0392b", "#c9a227", "#2e8b57"],
        text=[d(MW_MONTHLY), d(per_earner_mo), d(per_earner_mo)],
        textposition="outside",
    ))
    split_fig.update_layout(
        height=260, margin=dict(l=10, r=10, t=24, b=10),
        yaxis=dict(tickprefix="$", tickformat=","),
        plot_bgcolor="#fafbfc", paper_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
    )
    st.plotly_chart(split_fig, use_container_width=True)

st.markdown("---")

# =========================== Composition + neighborhoods ===========================
c1, c2 = st.columns(2)

with c1:
    st.markdown("### 2. Where the cost lives — single-adult monthly budget composition")
    st.caption(
        "MIT's single-adult Cook County monthly budget, by category. This view is fixed to the single-adult column "
        "because that is the breakdown directly reported in the MIT table — per-category splits for other household "
        "compositions should be read from MIT's published table, not proportionally estimated."
    )
    comp_df = pd.DataFrame(BUDGET_1A)
    comp_df["label"] = comp_df["cat"] + " ($" + comp_df["monthly"].astype(str) + ")"
    colors = ["#1f3a5f", "#c0392b", "#7f8c8d", "#2e8b57", "#8e44ad", "#2e75b6", "#c9a227", "#16a085"]
    comp_fig = go.Figure(go.Pie(
        labels=comp_df["label"], values=comp_df["monthly"],
        hole=0.5, marker=dict(colors=colors),
        textinfo="percent", hovertemplate="%{label}<br>$%{value:,.0f}/mo<extra></extra>",
    ))
    comp_fig.update_layout(height=360, margin=dict(l=10, r=10, t=10, b=10),
                           legend=dict(font=dict(size=11)))
    st.plotly_chart(comp_fig, use_container_width=True)
    st.caption(
        "Source: MIT Living Wage Calculator, Cook County IL, single-adult row ($/yr ÷ 12). "
        "Categories sum to $4,410/mo = $52,915/yr = $25.44/hr × 2,080 hrs (reconciles exactly)."
    )

with c2:
    st.markdown("### 3. Housing cost varies sharply across Chicago")
    st.caption(
        "The single citywide rent used in the MIT calculation averages across very different neighborhoods. "
        "HUD Small Area FMRs are set ZIP-by-ZIP because a single citywide rent would massively misstate local cost. "
        "Community-area poverty rates tell a parallel story."
    )
    nbh_df = pd.DataFrame(NEIGHBORHOODS)
    nbh_fig = go.Figure(go.Bar(
        x=nbh_df["name"], y=nbh_df["rate"],
        marker_color=[nbh_color(r) for r in nbh_df["rate"]],
        text=nbh_df["rate"].astype(str) + "%", textposition="outside",
        customdata=nbh_df["src"],
        hovertemplate="%{x}: %{y}%<br>%{customdata}<extra></extra>",
    ))
    nbh_fig.update_layout(
        height=420, margin=dict(l=10, r=10, t=20, b=80),
        yaxis=dict(ticksuffix="%", title="Poverty rate"),
        xaxis=dict(tickangle=-40),
        plot_bgcolor="#fafbfc", paper_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
    )
    st.plotly_chart(nbh_fig, use_container_width=True)
    st.caption(
        "Top-10 Chicago community-area (CA) poverty rates from Illinois Policy Institute's analysis of "
        "ACS 2019-2023 5-year estimates (released Dec 2024). Rogers Park and Lincoln Park (reference) are from the "
        "same ACS 2019-2023 vintage via Chicago Data Portal and CMAP. Note: 'CA' here = Chicago Community Area "
        "(one of the city's 77 official neighborhoods), not California."
    )

st.markdown("---")

# =========================== $30/hr scenario ===========================
st.markdown("### 4. What would close the gap? A $30/hr scenario")
st.caption(
    f"Slide to any wage floor between the current Chicago minimum and $35. The left bar is the minimum-wage paycheck, "
    f"the middle is the MIT living wage for {H['label']} (per earner), and the right is the proposed floor. "
    "Pure arithmetic — no behavioral effects assumed."
)

sc1, sc2, sc3 = st.columns([2, 1, 1])
with sc1:
    wage = st.slider("Proposed wage floor ($/hr)", min_value=16.60, max_value=35.0, value=30.0, step=0.10)
with sc2:
    st.markdown(
        f'<div class="kpi"><div class="klabel">Annual (2,080 hrs)</div><div class="kvalue">{d(wage*FT_HOURS)}</div></div>',
        unsafe_allow_html=True,
    )
with sc3:
    st.markdown(
        f'<div class="kpi"><div class="klabel">Raise vs. today</div><div class="kvalue">{d((wage-CHICAGO_MIN)*FT_HOURS)}</div></div>',
        unsafe_allow_html=True,
    )

scen_fig = go.Figure(go.Bar(
    x=["Chicago minimum", f"MIT LW — {H['label']} (per earner)", "Slider wage floor"],
    y=[CHICAGO_MIN * FT_HOURS, lw_hourly * FT_HOURS, wage * FT_HOURS],
    marker_color=["#c0392b", "#2e8b57", "#1f3a5f"],
    text=[d(CHICAGO_MIN*FT_HOURS), d(lw_hourly*FT_HOURS), d(wage*FT_HOURS)],
    textposition="outside",
))
scen_fig.update_layout(
    height=320, margin=dict(l=10, r=10, t=30, b=30),
    yaxis=dict(tickprefix="$", tickformat=",.0f"),
    plot_bgcolor="#fafbfc", paper_bgcolor="rgba(0,0,0,0)",
    showlegend=False,
)
st.plotly_chart(scen_fig, use_container_width=True)

annual = wage * FT_HOURS
scen_rows = [
    ("Chicago minimum wage",                                CHICAGO_MIN),
    (f"MIT living wage — {H['label']} (per earner)",        lw_hourly),
    ("Slider wage floor",                                   wage),
]
scen_df = pd.DataFrame([
    {
        "Benchmark": lbl,
        "Hourly": f"${h:,.2f}",
        "Annual (2,080 hrs)": d(h * FT_HOURS),
        "Gap vs. slider": "—" if (annual - h*FT_HOURS) == 0 else (f"+{d(annual - h*FT_HOURS)}" if annual > h*FT_HOURS else d(annual - h*FT_HOURS)),
    } for lbl, h in scen_rows
])
st.dataframe(scen_df, hide_index=True, use_container_width=True)

st.caption(
    "Illinois' 2019–2025 ramp from $8.25 to $15 reached 1.4M adult workers with an average ~$6,000 annual raise "
    "(Illinois Economic Policy Institute). The most recent real-world test of a sharply higher wage floor — "
    "California's $20 fast-food minimum — produced an 11% average wage increase for covered workers, a 1.5% "
    "price increase (~6¢ on a $4 item), and no measurable employment loss, per UC Berkeley IRLE's April 2026 update."
)

# =========================== Sources ===========================
with st.expander("Sources (click to expand)"):
    st.markdown("""
- [Chicago Office of Labor Standards — 2025 Minimum Wage Fact Sheet](https://www.chicago.gov/content/dam/city/depts/bacp/OSL/2025olsminimumwageenglish20250529fs.pdf)
- [City of Chicago — Minimum Wage overview](https://www.chicago.gov/city/en/depts/bacp/supp_info/minimumwageinformation.html)
- [Chicago Municipal Code 6-105-020](https://codelibrary.amlegal.com/codes/chicago/latest/chicago_il/0-0-0-2639811)
- [Illinois Department of Labor — Minimum Wage Law](https://labor.illinois.gov/laws-rules/fls/minimum-wage-law.html)
- [MIT Living Wage Calculator — Cook County, IL](https://livingwage.mit.edu/counties/17031)
- [MIT Living Wage Calculator — methodology](https://livingwage.mit.edu/pages/methodology)
- [MIT Living Wage Benchmark Series 2026 — Technical Documentation](https://livingwage.mit.edu/resources/living_wage_technical_documentation.pdf)
- [HUD User — Fair Market Rents (FY2026)](https://www.huduser.gov/portal/datasets/fmr.html)
- [HUD FY2026 FMR Documentation System](https://www.huduser.gov/portal/datasets/fmr/fmrs/FY2026_code/2026summary.odn)
- [HUD Small Area FMRs (Cook County ZIPs)](https://www.huduser.gov/portal/datasets/fmr/smallarea/index.html)
- [Apartment List — Cost of Living in Chicago (2025)](https://www.apartmentlist.com/renter-life/cost-of-living-in-chicago)
- [United Way of Metro Chicago — 2024 ALICE Report update](https://liveunitedchicago.org/about/press-release/2024-united-way-alice-report-update/)
- [United Way — 2024 ALICE 1-Sheeter, Cook County](https://liveunitedchicago.org/wp-content/uploads/2024/10/2024-ALICE-1-Sheeter-2.pdf)
- [Economic Policy Institute — Family Budget Calculator](https://www.epi.org/resources/budget/)
- [Illinois Policy Institute — Chicago poverty analysis](https://www.illinoispolicy.org/black-brown-chicago-neighborhoods-endure-highest-poverty-rates/)
- [City of Chicago Data Portal — SES Indicators](https://data.cityofchicago.org/Health-Human-Services/Per-Capita-Income/r6ad-wvtk)
- [Chicago Health Atlas — Poverty rate indicator](https://chicagohealthatlas.org/indicators/POV)
- [CMAP Community Data Snapshots (77 Chicago Community Areas)](https://cmap.illinois.gov/data/community-data-snapshots/)
- [UC Berkeley IRLE — California $20 fast-food minimum wage brief](https://irle.berkeley.edu/publications/brief/effects-of-the-20-california-fast-food-minimum-wage/)
- [UC Berkeley IRLE — Sosinskiy working paper on California's $20 minimum (Sep 2025)](https://irle.berkeley.edu/wp-content/uploads/2025/09/20_Minimum_Wage_in_CA_September-7-2025.pdf)
- [Fortune — April 2026 coverage of Berkeley update](https://fortune.com/2026/04/15/uc-berkeley-study-california-20-dollar-minimum-wage-food-prices-employment/)
- [Illinois Economic Policy Institute — Minimum wage analysis](https://www.illinoisepi.org/minimum-wage/)
""")

st.caption("Built for the Mayor's Office · April 2026 · All figures verified against primary sources.")
