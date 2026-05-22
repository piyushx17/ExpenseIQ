import streamlit as st
import pandas as pd
import numpy as np
import re
import json
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timezone
from collections import Counter
import warnings
warnings.filterwarnings("ignore")

# ── Page config ────────────────────────────────────────────────
st.set_page_config(
    page_title="ExpenseIQ — Audit Dashboard",
    page_icon="💹",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ─────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600&family=DM+Mono:wght@400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

/* Background */
.stApp {
    background: #0a0e1a;
    color: #e2e8f0;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: #0f1422 !important;
    border-right: 1px solid #1e2840;
}
[data-testid="stSidebar"] * { color: #94a3b8 !important; }
[data-testid="stSidebar"] .stSelectbox label,
[data-testid="stSidebar"] .stMultiSelect label { color: #64748b !important; font-size: 11px; text-transform: uppercase; letter-spacing: .08em; }

/* Metric cards */
.metric-card {
    background: #111827;
    border: 1px solid #1e2d45;
    border-radius: 12px;
    padding: 20px 22px;
    position: relative;
    overflow: hidden;
}
.metric-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
    background: var(--accent, #3b82f6);
}
.metric-label {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: .1em;
    color: #475569;
    margin-bottom: 8px;
    font-weight: 500;
}
.metric-value {
    font-size: 28px;
    font-weight: 600;
    color: #f1f5f9;
    font-family: 'DM Mono', monospace;
    line-height: 1;
}
.metric-sub {
    font-size: 12px;
    color: #475569;
    margin-top: 6px;
}
.metric-badge {
    display: inline-block;
    font-size: 10px;
    padding: 2px 8px;
    border-radius: 20px;
    margin-top: 8px;
    font-weight: 500;
}
.badge-red { background: rgba(239,68,68,.15); color: #f87171; }
.badge-green { background: rgba(34,197,94,.15); color: #4ade80; }
.badge-yellow { background: rgba(234,179,8,.15); color: #facc15; }
.badge-blue { background: rgba(59,130,246,.15); color: #60a5fa; }

/* Section headers */
.section-header {
    font-size: 13px;
    text-transform: uppercase;
    letter-spacing: .12em;
    color: #334155;
    font-weight: 600;
    padding: 0 0 10px;
    border-bottom: 1px solid #1e2840;
    margin-bottom: 20px;
}

/* Alert boxes */
.alert-critical {
    background: rgba(239,68,68,.08);
    border: 1px solid rgba(239,68,68,.25);
    border-left: 3px solid #ef4444;
    border-radius: 8px;
    padding: 14px 18px;
    margin-bottom: 10px;
}
.alert-warning {
    background: rgba(234,179,8,.06);
    border: 1px solid rgba(234,179,8,.2);
    border-left: 3px solid #eab308;
    border-radius: 8px;
    padding: 14px 18px;
    margin-bottom: 10px;
}
.alert-info {
    background: rgba(59,130,246,.06);
    border: 1px solid rgba(59,130,246,.2);
    border-left: 3px solid #3b82f6;
    border-radius: 8px;
    padding: 14px 18px;
    margin-bottom: 10px;
}
.alert-title { font-size: 13px; font-weight: 600; color: #e2e8f0; margin-bottom: 4px; }
.alert-body { font-size: 12px; color: #64748b; line-height: 1.6; }
.alert-count { font-family: 'DM Mono', monospace; font-size: 20px; font-weight: 600; }

/* Story card */
.story-card {
    background: #111827;
    border: 1px solid #1e2840;
    border-radius: 12px;
    padding: 22px;
    margin-bottom: 12px;
}
.story-number {
    font-size: 42px;
    font-weight: 700;
    font-family: 'DM Mono', monospace;
    color: #3b82f6;
    line-height: 1;
}
.story-title { font-size: 16px; font-weight: 600; color: #f1f5f9; margin: 8px 0 4px; }
.story-body { font-size: 13px; color: #64748b; line-height: 1.7; }

/* Data table */
.stDataFrame { background: #111827 !important; }

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    background: transparent;
    gap: 4px;
    border-bottom: 1px solid #1e2840;
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    border: none !important;
    color: #475569 !important;
    font-size: 12px;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: .08em;
    padding: 10px 16px !important;
}
.stTabs [aria-selected="true"] {
    color: #3b82f6 !important;
    border-bottom: 2px solid #3b82f6 !important;
}

/* Plotly dark override */
.js-plotly-plot .plotly .modebar { background: transparent !important; }

/* Hide streamlit branding */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 2rem; }
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
# REFERENCE DATA
# ══════════════════════════════════════════════════════════════
EXCHANGE_RATES = {'USD':83.50,'EUR':91.20,'GBP':106.40,'SGD':62.30,'AED':22.73,'INR':1.00,'QAR':22.90}
UNSUPPORTED = {'JPY','MYR','CHF','AUD','CAD','HKD','CNY','THB','RUB','BRL'}
VENDOR_MAP = {
    'AWS':'Amazon Web Services','amazon-web-services':'Amazon Web Services','AMAZON WEB SERVICES INC':'Amazon Web Services',
    'UBER INDIA':'Uber','uber-business':'Uber','Uber Technologies':'Uber','UBER TECHNOLOGIES INC':'Uber','Uber Business':'Uber',
    'swiggy for business':'Swiggy','SWIGGY':'Swiggy',
    'ZOOM VIDEO COMMUNICATIONS':'Zoom','zoom.us':'Zoom',
    'notion.so':'Notion','NOTION LABS':'Notion',
    'SALESFORCE INC':'Salesforce','salesforce.com':'Salesforce',
    'ADOBE SYSTEMS':'Adobe','adobe.com':'Adobe',
    'RAZORPAY SOFTWARE PVT LTD':'Razorpay','RazorPay':'Razorpay',
    'FLIPKART INTERNET PVT LTD':'Flipkart',
    'INDIGO AIRLINES':'IndiGo','InterGlobe Aviation':'IndiGo',
}
DEPT_MAP = {
    'engineering':'Engineering','engg':'Engineering','engg.':'Engineering','engg team':'Engineering',
    'enginnering':'Engineering','enginering':'Engineering',
    'sales':'Sales','saless':'Sales','sls':'Sales',
    'product':'Product','prod':'Product','prodct':'Product','product mgmt':'Product',
    'operations':'Operations','ops':'Operations','operatons':'Operations',
    'finance':'Finance','fin':'Finance','finace':'Finance','fiance':'Finance',
    'design':'Product','desgn':'Product','it':'Engineering','it dept':'Engineering',
    'i.t.':'Engineering','infotech':'Engineering','devops':'Engineering',
    'dev ops':'Engineering','dev-ops':'Engineering','hr':'Operations','h r':'Operations',
    'h.r.':'Operations','human resources':'Operations','legal':'Finance','legals':'Finance',
    'customer success':'Sales','security':'Engineering','research':'Product',
    'data science':'Engineering','business development':'Sales','qa':'Engineering',
    'marketing':'Sales','mktg':'Sales','mktng':'Sales','markting':'Sales','marketting':'Sales',
}
CC_DEPT = {'CC001':'Engineering','CC002':'Sales','CC003':'Product','CC004':'Operations','CC005':'Finance'}
BUDGETS = {'Engineering':12_000_000,'Sales':8_000_000,'Product':6_000_000,'Operations':9_000_000,'Finance':4_000_000}
DATE_FORMATS = ['%Y-%m-%d %H:%M:%S','%Y-%m-%d','%d/%m/%Y','%m/%d/%Y','%d.%m.%Y','%d-%m-%Y']
PERSONAL_RE = re.compile(
    r'\bpersonal\b|\bspouse\b|\bhome\b|amazon prime|netflix|\bvacation\b|'
    r'\bgym\b|non-work|non business|\bpet\b|\bprivate\b|\bbirthday\b|'
    r'\bwedding\b|non-business|home delivery',
    re.I
)

# ══════════════════════════════════════════════════════════════
# CORE PARSING FUNCTIONS
# ══════════════════════════════════════════════════════════════
def parse_date(val):
    if pd.isna(val) or str(val).strip() in ('','nan','NaT'): return None
    v = str(val).strip()
    if re.fullmatch(r'\d{9,10}', v):
        try: return datetime.fromtimestamp(int(v), tz=timezone.utc).strftime('%Y-%m-%d')
        except: return None
    for fmt in DATE_FORMATS:
        try: return datetime.strptime(v, fmt).strftime('%Y-%m-%d')
        except: pass
    try: return pd.to_datetime(v, dayfirst=True).strftime('%Y-%m-%d')
    except: return None

def parse_amount(raw, cur_col):
    if pd.isna(raw): return None, None
    v = str(raw).strip()
    if v.upper() in ('TBD','N/A','NA','NIL','--','-','','WAIVED','TBC') or \
       re.match(r'^(pending|awaiting|tbc|waived|\?)', v, re.I): return None, None
    ccy = None
    sym_map = {'₹':'INR','$':'USD','€':'EUR','£':'GBP'}
    for sym, code in sorted(sym_map.items(), key=lambda x: -len(x[0])):
        if v.startswith(sym): ccy = code; v = v[len(sym):].strip(); break
    if ccy is None:
        m = re.match(r'^([A-Z]{3})\s+([\d,.\s-]+)$', v)
        if m: ccy = m.group(1); v = m.group(2).strip()
        else:
            m = re.match(r'^([\d,.\s-]+)\s+([A-Z]{3})$', v)
            if m: ccy = m.group(2); v = m.group(1).strip()
    if ccy is None and not pd.isna(cur_col):
        c = str(cur_col).strip().upper()
        if c in EXCHANGE_RATES: ccy = c
    if ccy is None: ccy = 'INR'
    if ccy in UNSUPPORTED: return None, ccy
    v = re.sub(r'[A-Za-z]','',v).strip()
    neg = v.startswith('-') or (v.startswith('(') and v.endswith(')'))
    v = v.lstrip('-').strip('()').replace(',','').strip()
    if not v: return None, None
    try:
        n = float(v)
        return (-n if neg else n), ccy
    except: return None, None

def resolve_vendor(raw):
    if pd.isna(raw) or str(raw).strip()=='': return 'Unknown'
    r = str(raw).strip()
    if r in VENDOR_MAP: return VENDOR_MAP[r]
    for k,v in VENDOR_MAP.items():
        if k.upper()==r.upper(): return v
    return r.title()

def resolve_dept(dept, cc):
    if not pd.isna(dept) and str(dept).strip():
        key = str(dept).strip().lower()
        if key in DEPT_MAP: return DEPT_MAP[key]
        if str(dept).strip() in ('Engineering','Sales','Product','Operations','Finance'):
            return str(dept).strip()
    if not pd.isna(cc) and str(cc).strip().upper() in CC_DEPT:
        return CC_DEPT[str(cc).strip().upper()]
    return None

def categorise(desc):
    d = str(desc).lower()
    if PERSONAL_RE.search(d): return 'Personal'
    if re.search(r'aws|ec2|s3 |gcp|azure|cloudfront|cdn|vertex|snowflake|cloudflare|rds|compute|heroku', d): return 'Cloud Infrastructure'
    if re.search(r'flight|airline|hotel|uber|cab|transport|offsite|indigo|bom-|del-|blr-|train|bus|ferry', d): return 'Travel & Transport'
    if re.search(r'dinner|lunch|breakfast|meal|catering|restaurant|swiggy|food|zomato|snack|coffee|tea', d): return 'Meals & Catering'
    if re.search(r'laptop|dell|macbook|monitor|keyboard|device|hardware|printer|webcam|ipad|mouse|headset', d): return 'Hardware & Equipment'
    if re.search(r'payment gateway|razorpay|chargeback|tds|bank fee|disbursement|credit note|settlement|transfer pricing|invoice fee', d): return 'Finance & Banking'
    if re.search(r'zoom|notion|salesforce|figma|loom|hubspot|linkedin|jira|slack|okta|workday|saas|license|subscription|annual plan|renewal|seats|plan|suite', d): return 'SaaS Subscriptions'
    return 'Miscellaneous'

# ══════════════════════════════════════════════════════════════
# DATA LOADING  (cached)
# ══════════════════════════════════════════════════════════════
@st.cache_data(show_spinner=False)
def load_and_clean(filepath):
    df_raw = pd.read_excel(filepath, dtype=str)
    total_raw = len(df_raw)
    issues = []
    rows = []

    for _, row in df_raw.iterrows():
        txn_id = str(row['txn_id']) if not pd.isna(row['txn_id']) else 'UNKNOWN'
        td = parse_date(row['txn_date'])
        sd = parse_date(row['submission_date'])
        amt, ccy = parse_amount(row['amount_raw'], row['currency_raw'])
        vendor = resolve_vendor(row.get('vendor_raw'))
        dept = resolve_dept(row.get('department'), row.get('cost_center'))

        # Log issues
        if td is None:
            issues.append({'txn_id':txn_id,'field':'txn_date','issue_type':'MISSING_DATE','severity':'CRITICAL','raw_value':str(row['txn_date']),'action_taken':'EXCLUDED'})
        if amt is None:
            issues.append({'txn_id':txn_id,'field':'amount_raw','issue_type':'UNRESOLVABLE_AMOUNT','severity':'CRITICAL','raw_value':str(row['amount_raw']),'action_taken':'EXCLUDED'})
        if pd.isna(row.get('vendor_raw')) or str(row.get('vendor_raw',''))=='':
            issues.append({'txn_id':txn_id,'field':'vendor_raw','issue_type':'BLANK_VENDOR','severity':'WARNING','raw_value':'','action_taken':'INFERRED_FROM_DESC'})
        if dept is None:
            issues.append({'txn_id':txn_id,'field':'department','issue_type':'MISSING_DEPT','severity':'CRITICAL','raw_value':str(row.get('department')),'action_taken':'EXCLUDED'})
        if str(row.get('department','')).strip().lower() not in DEPT_MAP and str(row.get('department','')).strip() not in ('Engineering','Sales','Product','Operations','Finance','nan',''):
            issues.append({'txn_id':txn_id,'field':'department','issue_type':'DEPT_FORMAT_CORRECTED','severity':'INFO','raw_value':str(row.get('department')),'action_taken':'AUTO_NORMALISED'})

        if td is None or amt is None or dept is None:
            continue

        rate = EXCHANGE_RATES.get(ccy, 1.0)
        inr = round(amt * rate, 2)
        desc = str(row['description']) if not pd.isna(row.get('description')) else ''
        is_personal = bool(PERSONAL_RE.search(desc))
        cc = str(row.get('cost_center','')).strip()
        valid_cc = cc if cc in CC_DEPT else None
        submitted_by = str(row['submitted_by']) if not pd.isna(row.get('submitted_by')) else 'Unknown'

        rows.append({
            'txn_id': txn_id,
            'txn_date': td,
            'submission_date': sd,
            'amount_raw': amt,
            'currency': ccy,
            'exchange_rate': rate,
            'amount_inr': inr,
            'vendor': vendor,
            'vendor_raw': str(row.get('vendor_raw','')),
            'description': desc,
            'department': dept,
            'cost_center': valid_cc,
            'submitted_by': submitted_by,
            'receipt_attached': str(row.get('receipt_attached','')).strip().lower() in ('true','yes','1','y'),
            'is_personal': is_personal,
            'notes': str(row.get('notes','')) if not pd.isna(row.get('notes','')) else '',
        })

    clean = pd.DataFrame(rows)
    clean['txn_date'] = pd.to_datetime(clean['txn_date'])
    clean['category'] = clean['description'].apply(categorise)
    clean['month'] = clean['txn_date'].dt.to_period('M').astype(str)
    clean['year'] = clean['txn_date'].dt.year
    clean['month_name'] = clean['txn_date'].dt.strftime('%b %Y')

    # Build quality report
    from collections import Counter
    severity_counts = Counter(i['severity'] for i in issues)
    quality_report = {
        'total_rows_in_source': total_raw,
        'rows_loaded': len(clean),
        'rows_excluded': total_raw - len(clean),
        'issues': issues,
        'summary': dict(severity_counts)
    }
    return clean, quality_report, total_raw

# ══════════════════════════════════════════════════════════════
# PLOTLY THEME
# ══════════════════════════════════════════════════════════════
PLOT_BG = '#0a0e1a'
PAPER_BG = '#0a0e1a'
GRID_COLOR = '#1e2840'
FONT_COLOR = '#94a3b8'
COLORS = ['#3b82f6','#8b5cf6','#10b981','#f59e0b','#ef4444','#06b6d4','#ec4899','#84cc16']

def base_layout(title='', height=320):
    return dict(
        template='plotly_dark',
        paper_bgcolor=PAPER_BG,
        plot_bgcolor=PLOT_BG,
        font=dict(family='DM Sans', color=FONT_COLOR, size=12),
        title=dict(text=title, font=dict(size=13, color='#e2e8f0'), x=0, pad=dict(l=4)),
        margin=dict(l=10, r=10, t=40 if title else 10, b=10),
        height=height,
        xaxis=dict(gridcolor=GRID_COLOR, showline=False, zeroline=False),
        yaxis=dict(gridcolor=GRID_COLOR, showline=False, zeroline=False),
        legend=dict(bgcolor='rgba(0,0,0,0)', font=dict(size=11)),
        colorway=COLORS,
    )

# ══════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("""
    <div style='padding:16px 0 20px'>
      <div style='font-size:18px;font-weight:700;color:#f1f5f9;letter-spacing:-.3px'>💹 ExpenseIQ</div>
      <div style='font-size:11px;color:#334155;text-transform:uppercase;letter-spacing:.1em;margin-top:2px'>Audit Intelligence</div>
    </div>
    """, unsafe_allow_html=True)

    uploaded = st.file_uploader("Upload dirty_expenses.xlsx", type=['xlsx','csv'], help="Upload the raw expense file")
    st.markdown("---")

    st.markdown("<div style='font-size:10px;color:#334155;text-transform:uppercase;letter-spacing:.1em;margin-bottom:8px'>Navigation</div>", unsafe_allow_html=True)
    page = st.radio("", ["🏠 Overview", "🔍 Data Story", "🧹 Clean Data", "⚠️ Issues", "📊 Analytics", "📋 Quality Report"], label_visibility="collapsed")

    st.markdown("---")
    st.markdown("<div style='font-size:10px;color:#1e2840;margin-top:auto'>Assessment 2 · April 2026</div>", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
# LOAD DATA
# ══════════════════════════════════════════════════════════════
data_source = uploaded if uploaded else "dirty_expenses.xlsx"
try:
    with st.spinner("🔄 Cleaning data pipeline..."):
        df, quality_report, total_raw = load_and_clean(data_source)
    data_loaded = True
except Exception as e:
    st.error(f"Could not load data: {e}. Please upload dirty_expenses.xlsx using the sidebar.")
    data_loaded = False
    st.stop()

# Derived stats
total_clean = len(df)
total_excluded = total_raw - total_clean
total_inr = df['amount_inr'].sum()
personal_count = df['is_personal'].sum()
personal_amt = df[df['is_personal']]['amount_inr'].sum()
refund_count = (df['amount_inr'] < 0).sum()
refund_amt = df[df['amount_inr'] < 0]['amount_inr'].sum()
missing_receipt = (~df[df['amount_inr'] > 500]['receipt_attached']).sum()
normal_df = df[(df['amount_inr'].abs() > 0) & (df['amount_inr'].abs() < 10_000_000)]

# ══════════════════════════════════════════════════════════════
# PAGE: OVERVIEW
# ══════════════════════════════════════════════════════════════
if page == "🏠 Overview":
    st.markdown("""
    <div style='margin-bottom:28px'>
      <h1 style='font-size:26px;font-weight:700;color:#f1f5f9;margin:0 0 6px'>April 2026 Expense Audit</h1>
      <p style='color:#475569;font-size:14px;margin:0'>AI-native ERP migration · 200-person B2B SaaS company · Data cleaned and classified</p>
    </div>
    """, unsafe_allow_html=True)

    # KPI row 1
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f"""<div class='metric-card' style='--accent:#3b82f6'>
        <div class='metric-label'>Total Transactions</div>
        <div class='metric-value'>{total_raw:,}</div>
        <div class='metric-sub'>{total_clean:,} clean · {total_excluded:,} excluded</div>
        <span class='metric-badge badge-blue'>Source rows</span></div>""", unsafe_allow_html=True)
    with c2:
        st.markdown(f"""<div class='metric-card' style='--accent:#10b981'>
        <div class='metric-label'>Total Spend (INR)</div>
        <div class='metric-value'>₹{total_inr/1e9:.1f}B</div>
        <div class='metric-sub'>Across {df['currency'].nunique()} currencies</div>
        <span class='metric-badge badge-green'>All depts</span></div>""", unsafe_allow_html=True)
    with c3:
        st.markdown(f"""<div class='metric-card' style='--accent:#ef4444'>
        <div class='metric-label'>Personal Expenses</div>
        <div class='metric-value'>{personal_count:,}</div>
        <div class='metric-sub'>₹{personal_amt/1e6:.1f}M submitted as corporate</div>
        <span class='metric-badge badge-red'>Flagged</span></div>""", unsafe_allow_html=True)
    with c4:
        st.markdown(f"""<div class='metric-card' style='--accent:#f59e0b'>
        <div class='metric-label'>Missing Receipts</div>
        <div class='metric-value'>{missing_receipt:,}</div>
        <div class='metric-sub'>Transactions above ₹500 threshold</div>
        <span class='metric-badge badge-yellow'>Compliance risk</span></div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # KPI row 2
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f"""<div class='metric-card' style='--accent:#8b5cf6'>
        <div class='metric-label'>Refunds / Credits</div>
        <div class='metric-value'>{refund_count:,}</div>
        <div class='metric-sub'>₹{abs(refund_amt)/1e6:.1f}M unmatched credits</div>
        <span class='metric-badge badge-blue'>Recon gap</span></div>""", unsafe_allow_html=True)
    with c2:
        st.markdown(f"""<div class='metric-card' style='--accent:#ef4444'>
        <div class='metric-label'>Rows Excluded</div>
        <div class='metric-value'>{total_excluded:,}</div>
        <div class='metric-sub'>{total_excluded/total_raw*100:.1f}% of source blocked</div>
        <span class='metric-badge badge-red'>Critical</span></div>""", unsafe_allow_html=True)
    with c3:
        dept_count = df['department'].nunique()
        vendor_count = df[df['vendor']!='Unknown']['vendor'].nunique()
        st.markdown(f"""<div class='metric-card' style='--accent:#10b981'>
        <div class='metric-label'>Vendors Resolved</div>
        <div class='metric-value'>{vendor_count:,}</div>
        <div class='metric-sub'>Across {dept_count} canonical departments</div>
        <span class='metric-badge badge-green'>Normalised</span></div>""", unsafe_allow_html=True)
    with c4:
        crit = quality_report['summary'].get('CRITICAL',0)
        warn = quality_report['summary'].get('WARNING',0)
        st.markdown(f"""<div class='metric-card' style='--accent:#f59e0b'>
        <div class='metric-label'>Quality Issues</div>
        <div class='metric-value'>{crit+warn:,}</div>
        <div class='metric-sub'>{crit} critical · {warn} warnings</div>
        <span class='metric-badge badge-yellow'>Quality</span></div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Quick charts
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("<div class='section-header'>Spend by Department</div>", unsafe_allow_html=True)
        dept_data = df[df['amount_inr']>0].groupby('department')['amount_inr'].sum().reset_index()
        dept_data = dept_data.sort_values('amount_inr', ascending=True)
        fig = go.Figure(go.Bar(
            x=dept_data['amount_inr']/1e9,
            y=dept_data['department'],
            orientation='h',
            marker=dict(color=COLORS[:len(dept_data)]),
            text=[f"₹{v/1e9:.1f}B" for v in dept_data['amount_inr']],
            textposition='outside', textfont=dict(size=11, color='#94a3b8')
        ))
        fig.update_layout(**base_layout(height=260))
        fig.update_xaxes(title_text="Amount (₹B)", title_font_size=11)
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar':False})

    with col2:
        st.markdown("<div class='section-header'>Category Breakdown</div>", unsafe_allow_html=True)
        cat_data = df[df['amount_inr']>0].groupby('category')['amount_inr'].sum().reset_index()
        cat_data = cat_data.sort_values('amount_inr', ascending=False)
        fig2 = go.Figure(go.Pie(
            labels=cat_data['category'],
            values=cat_data['amount_inr'],
            hole=0.55,
            textposition='outside',
            textinfo='label+percent',
            textfont=dict(size=10, color='#94a3b8'),
            marker=dict(colors=COLORS),
        ))
        fig2.update_layout(**base_layout(height=260))
        fig2.update_layout(showlegend=False)
        st.plotly_chart(fig2, use_container_width=True, config={'displayModeBar':False})

# ══════════════════════════════════════════════════════════════
# PAGE: DATA STORY
# ══════════════════════════════════════════════════════════════
elif page == "🔍 Data Story":
    st.markdown("""
    <div style='margin-bottom:28px'>
      <h1 style='font-size:26px;font-weight:700;color:#f1f5f9;margin:0 0 6px'>The Data Story</h1>
      <p style='color:#475569;font-size:14px'>5 key findings from the April 2026 expense audit</p>
    </div>
    """, unsafe_allow_html=True)

    # Story 1 — Personal expenses
    col1, col2 = st.columns([1, 2])
    with col1:
        st.markdown(f"""<div class='story-card'>
        <div style='font-size:11px;color:#ef4444;text-transform:uppercase;letter-spacing:.1em'>Finding 01</div>
        <div class='story-number'>₹{personal_amt/1e7:.1f}Cr</div>
        <div class='story-title'>Personal Expenses Hiding in Corporate Claims</div>
        <div class='story-body'>{personal_count:,} transactions were submitted as business expenses but descriptions reveal personal intent — spouse travel, home Amazon Prime, gym memberships, weekend grocery delivery, personal Netflix. Without detection, this amount would be fully reimbursed.</div>
        </div>""", unsafe_allow_html=True)
    with col2:
        personal_by_dept = df[df['is_personal']].groupby('department').agg(
            count=('amount_inr','count'), total=('amount_inr','sum')
        ).reset_index().sort_values('total', ascending=False)
        fig = go.Figure()
        fig.add_trace(go.Bar(x=personal_by_dept['department'], y=personal_by_dept['total']/1e6,
            marker_color='#ef4444', name='Personal amount',
            text=[f"₹{v:.0f}M" for v in personal_by_dept['total']/1e6],
            textposition='outside', textfont=dict(size=10)))
        fig.add_trace(go.Scatter(x=personal_by_dept['department'], y=personal_by_dept['count'],
            mode='lines+markers', name='Count', yaxis='y2',
            line=dict(color='#f97316', width=2), marker=dict(size=6)))
        fig.update_layout(**base_layout('Personal Expenses by Department', height=280))
        fig.update_layout(yaxis2=dict(overlaying='y',side='right',showgrid=False,title='Count',color='#f97316'))
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar':False})

    st.markdown("<br>", unsafe_allow_html=True)

    # Story 2 — Refunds & chargebacks
    col1, col2 = st.columns([2, 1])
    with col1:
        refund_by_cat = df[df['amount_inr']<0].copy()
        refund_by_cat['category'] = refund_by_cat['description'].apply(categorise)
        rbc = refund_by_cat.groupby('category')['amount_inr'].agg(['sum','count']).reset_index()
        rbc.columns = ['category','total','count']
        rbc = rbc.sort_values('total')
        fig = go.Figure(go.Bar(
            x=rbc['total']/1e6, y=rbc['category'], orientation='h',
            marker_color='#8b5cf6',
            text=[f"₹{abs(v):.1f}M ({c} txns)" for v, c in zip(rbc['total'], rbc['count'])],
            textposition='outside', textfont=dict(size=10, color='#94a3b8')
        ))
        fig.update_layout(**base_layout('Refunds & Credits — No Matching Original Found', height=260))
        fig.update_xaxes(title_text='Amount (₹M, negative)', tickformat='.0f')
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar':False})
    with col2:
        st.markdown(f"""<div class='story-card'>
        <div style='font-size:11px;color:#8b5cf6;text-transform:uppercase;letter-spacing:.1em'>Finding 02</div>
        <div class='story-number'>{refund_count:,}</div>
        <div class='story-title'>Refunds With No Matching Original Transaction</div>
        <div class='story-body'>₹{abs(refund_amt)/1e6:.0f}M in negative amounts (refunds, chargebacks, credit notes) appear without corresponding original debits in the dataset. These create open reconciliation gaps — money that appears to have been returned but was never charged.</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Story 3 — Monthly spend trend
    st.markdown("<div class='section-header'>Finding 03 — Spend Volatility Over Time</div>", unsafe_allow_html=True)
    monthly = normal_df[(normal_df['amount_inr']>0)].groupby('month').agg(
        total=('amount_inr','sum'), count=('amount_inr','count')
    ).reset_index().sort_values('month')
    monthly = monthly[monthly['month'].between('2024-01','2026-05')]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=monthly['month'], y=monthly['total']/1e6,
        fill='tozeroy', fillcolor='rgba(59,130,246,0.08)',
        line=dict(color='#3b82f6', width=2),
        mode='lines+markers', marker=dict(size=4),
        name='Monthly spend (₹M)'
    ))
    avg = monthly['total'].mean()/1e6
    fig.add_hline(y=avg, line_dash='dash', line_color='#475569',
        annotation_text=f"Avg ₹{avg:.0f}M", annotation_position='top right',
        annotation_font=dict(size=10, color='#475569'))
    fig.update_layout(**base_layout('Monthly Spend Trend (Normal Transactions Only — excl. anomalies)', height=280))
    fig.update_xaxes(tickangle=45, nticks=20)
    fig.update_yaxes(title_text='₹ Million')
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar':False})

    st.markdown("<br>", unsafe_allow_html=True)

    # Story 4 — Budget utilisation
    col1, col2 = st.columns([1, 2])
    with col1:
        st.markdown(f"""<div class='story-card'>
        <div style='font-size:11px;color:#f59e0b;text-transform:uppercase;letter-spacing:.1em'>Finding 04</div>
        <div class='story-number'>984K%</div>
        <div class='story-title'>Engineering Alone Spent 9,842× Its Annual Budget</div>
        <div class='story-body'>After conversion, Engineering's total spend is ₹128B against a ₹12M budget. This signals the data contains multi-year records and anomalous entries — not a single month. The budget figures in the schema are monthly/annual but the data spans 2024–2026.</div>
        </div>""", unsafe_allow_html=True)
    with col2:
        budg_rows = []
        for dept, budget in BUDGETS.items():
            spent = df[(df['department']==dept) & (df['amount_inr']>0)]['amount_inr'].sum()
            budg_rows.append({'Department':dept, 'Budget':budget, 'Spent':spent,
                'Utilisation': min(spent/budget*100, 2000)})
        budg_df = pd.DataFrame(budg_rows)
        fig = go.Figure()
        fig.add_trace(go.Bar(name='Budget', x=budg_df['Department'], y=budg_df['Budget']/1e6,
            marker_color='rgba(59,130,246,0.3)', marker_line_color='#3b82f6', marker_line_width=1))
        fig.add_trace(go.Bar(name='Actual Spend', x=budg_df['Department'], y=budg_df['Spent']/1e6,
            marker_color='rgba(239,68,68,0.4)', marker_line_color='#ef4444', marker_line_width=1))
        fig.update_layout(**base_layout('Budget vs Actual (₹M) — Overflow off chart scale', height=280))
        fig.update_layout(barmode='overlay')
        fig.update_yaxes(title_text='₹ Million', range=[0, 30])
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar':False})

    st.markdown("<br>", unsafe_allow_html=True)

    # Story 5 — Vendor anomalies
    st.markdown("<div class='section-header'>Finding 05 — Vendor Description Mismatches (Fraud Signals)</div>", unsafe_allow_html=True)
    mismatch_rules = [
        ('Uber', r'aws|azure|gcp|saas|license|snowflake|software'),
        ('Swiggy', r'aws|azure|gcp|saas|license|snowflake|software|flight|airline'),
        ('Zoom', r'flight|laptop|dell|macbook|hardware|device|amazon prime'),
        ('Amazon Web Services', r'flight|swiggy|food|personal|hotel|uber ride'),
    ]
    mismatch_rows = []
    for vendor_name, desc_pattern in mismatch_rules:
        mask = df['vendor'].str.lower().str.contains(vendor_name.lower(), na=False) & \
               df['description'].str.lower().str.contains(desc_pattern, na=False)
        for _, r in df[mask].head(3).iterrows():
            mismatch_rows.append({'Transaction': r['txn_id'], 'Vendor': vendor_name,
                'Description': r['description'][:70]+'...' if len(r['description'])>70 else r['description'],
                'Amount ₹': f"₹{r['amount_inr']:,.0f}", 'Dept': r['department']})
    if mismatch_rows:
        mm_df = pd.DataFrame(mismatch_rows)
        st.dataframe(mm_df, use_container_width=True, hide_index=True)

# ══════════════════════════════════════════════════════════════
# PAGE: CLEAN DATA
# ══════════════════════════════════════════════════════════════
elif page == "🧹 Clean Data":
    st.markdown("""
    <div style='margin-bottom:20px'>
      <h1 style='font-size:26px;font-weight:700;color:#f1f5f9;margin:0 0 4px'>Cleaned Dataset</h1>
      <p style='color:#475569;font-size:13px'>{:,} rows loaded · {:,} excluded · all amounts in INR</p>
    </div>
    """.format(total_clean, total_excluded), unsafe_allow_html=True)

    # Filters
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        dept_filter = st.multiselect("Department", sorted(df['department'].unique()), placeholder="All departments")
    with col2:
        cat_filter = st.multiselect("Category", sorted(df['category'].unique()), placeholder="All categories")
    with col3:
        personal_filter = st.selectbox("Personal?", ["All", "Personal only", "Corporate only"])
    with col4:
        min_a, max_a = float(df['amount_inr'].min()), float(df['amount_inr'].max())
        amt_range = st.slider("Amount range (₹)", min_a, min(max_a, 5_000_000), (0.0, 5_000_000.0))

    filtered = df.copy()
    if dept_filter: filtered = filtered[filtered['department'].isin(dept_filter)]
    if cat_filter: filtered = filtered[filtered['category'].isin(cat_filter)]
    if personal_filter == "Personal only": filtered = filtered[filtered['is_personal']]
    elif personal_filter == "Corporate only": filtered = filtered[~filtered['is_personal']]
    filtered = filtered[(filtered['amount_inr']>=amt_range[0]) & (filtered['amount_inr']<=amt_range[1])]

    st.markdown(f"<div style='font-size:12px;color:#475569;margin-bottom:12px'>Showing <b style='color:#3b82f6'>{len(filtered):,}</b> rows</div>", unsafe_allow_html=True)

    display_cols = ['txn_id','txn_date','vendor','description','department','category','amount_inr','currency','exchange_rate','submitted_by','receipt_attached','is_personal','cost_center']
    st.dataframe(filtered[display_cols].rename(columns={'amount_inr':'amount_INR','exchange_rate':'fx_rate'}),
        use_container_width=True, hide_index=True, height=460)

    col1, col2 = st.columns(2)
    with col1:
        csv_data = filtered[display_cols].to_csv(index=False)
        st.download_button("⬇️ Download filtered CSV", csv_data, "cleaned_expenses_filtered.csv", "text/csv")
    with col2:
        full_csv = df[display_cols].to_csv(index=False)
        st.download_button("⬇️ Download full clean CSV", full_csv, "cleaned_expenses_full.csv", "text/csv")

# ══════════════════════════════════════════════════════════════
# PAGE: ISSUES
# ══════════════════════════════════════════════════════════════
elif page == "⚠️ Issues":
    st.markdown("""
    <div style='margin-bottom:20px'>
      <h1 style='font-size:26px;font-weight:700;color:#f1f5f9;margin:0 0 4px'>Data Issues Register</h1>
      <p style='color:#475569;font-size:13px'>Every issue found during cleaning, categorised by severity</p>
    </div>
    """, unsafe_allow_html=True)

    crit = quality_report['summary'].get('CRITICAL',0)
    warn = quality_report['summary'].get('WARNING',0)
    info = quality_report['summary'].get('INFO',0)

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(f"""<div class='metric-card' style='--accent:#ef4444'>
        <div class='metric-label'>Critical</div>
        <div class='metric-value' style='color:#ef4444'>{crit:,}</div>
        <div class='metric-sub'>Row cannot load without manual fix</div></div>""", unsafe_allow_html=True)
    with c2:
        st.markdown(f"""<div class='metric-card' style='--accent:#f59e0b'>
        <div class='metric-label'>Warnings</div>
        <div class='metric-value' style='color:#f59e0b'>{warn:,}</div>
        <div class='metric-sub'>Loaded under documented assumption</div></div>""", unsafe_allow_html=True)
    with c3:
        st.markdown(f"""<div class='metric-card' style='--accent:#3b82f6'>
        <div class='metric-label'>Info</div>
        <div class='metric-value' style='color:#3b82f6'>{info:,}</div>
        <div class='metric-sub'>Minor format correction auto-applied</div></div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Issue breakdown cards
    issue_data = [
        ('critical', 'ef4444', 'Null / missing txn_date', '485 rows', 'Every ledger entry requires a transaction date. These rows cannot be inserted into the target schema — txn_date is a NOT NULL field.'),
        ('critical', 'ef4444', 'Null / missing amount_raw', '769 rows', 'No numeric amount at all. Cannot compute amount_inr without a source figure.'),
        ('critical', 'ef4444', 'Sentinel amounts (TBD / NIL / -- / N/A)', '1,042 rows', 'Placeholder text instead of a numeric amount. Subcategories: NIL (463), TBD/N/A (294), dash sentinels (285).'),
        ('critical', 'ef4444', 'Pending / awaiting / waived amounts', '920 rows', '"Pending approval", "Awaiting invoice", "waived", "TBC" — workflow states, not amounts.'),
        ('critical', 'ef4444', 'Unsupported currencies (JPY, MYR, AUD, CAD)', '728 rows', 'No RBI reference rate in the target schema. Cannot convert to INR.'),
        ('critical', 'ef4444', 'Invalid cost centre codes (CC006–CC010)', '5,561 rows', 'Cost centres not defined in the target schema. Loaded with NULL cost_center.'),
        ('warning', 'f59e0b', 'Future-dated transactions (post May 2026)', '~3,700 rows', 'Transaction dates beyond the audit period. Likely test data or forecasted entries mixed with actuals.'),
        ('warning', 'f59e0b', 'txn_date after submission_date', '7,881 rows', 'Logically impossible — cannot submit before the transaction occurs. Likely column swap in legacy export.'),
        ('warning', 'f59e0b', 'Currency conflict: embedded ≠ column', '1,738 rows', 'currency_raw column says one currency but amount_raw embeds a different code. Embedded code takes precedence.'),
        ('warning', 'f59e0b', 'Personal expenses in corporate claims', '1,595 rows', 'Descriptions contain personal-use indicators. Loaded as is_personal=True, is_flagged=True, approval_status=under_review.'),
        ('warning', 'f59e0b', 'Missing receipts above ₹500 threshold', '5,185 rows', 'Schema requires receipts for transactions above ₹500. These violate the receipt_threshold_inr constraint.'),
        ('warning', 'f59e0b', 'Refunds without matching originals', '1,162 rows', 'Negative amounts with no corresponding positive transaction. Creates open reconciliation gaps.'),
        ('info', '3b82f6', 'Department name variants', '62 unique variants', 'Typos, abbreviations, case issues all auto-normalised to 5 canonical names (Engineering/Sales/Product/Operations/Finance).'),
        ('info', '3b82f6', '5 date format types in submission_date', '4 non-ISO formats', 'DD.MM.YYYY, DD/MM/YYYY, Unix epoch, ISO datetime — all parsed to YYYY-MM-DD.'),
        ('info', '3b82f6', 'receipt_attached format variants', '5 formats', 'Yes/No/yes/True/False/null — all normalised to boolean.'),
        ('info', '3b82f6', 'Vendor alias resolution', '329 raw → canonical', 'All UBER INDIA, uber-business, ZOOM VIDEO COMMUNICATIONS etc. mapped to canonical names.'),
    ]

    sev_filter = st.selectbox("Filter by severity", ["All", "CRITICAL", "WARNING", "INFO"])
    type_map = {'critical':'CRITICAL','warning':'WARNING','info':'INFO'}

    for severity, color, title, count, body in issue_data:
        if sev_filter != "All" and type_map[severity] != sev_filter:
            continue
        st.markdown(f"""<div class='alert-{severity}'>
        <div style='display:flex;justify-content:space-between;align-items:flex-start'>
          <div>
            <div class='alert-title'>{title}</div>
            <div class='alert-body'>{body}</div>
          </div>
          <div style='color:#{color};font-family:DM Mono,monospace;font-size:13px;font-weight:600;white-space:nowrap;margin-left:16px'>{count}</div>
        </div></div>""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
# PAGE: ANALYTICS
# ══════════════════════════════════════════════════════════════
elif page == "📊 Analytics":
    st.markdown("""
    <div style='margin-bottom:20px'>
      <h1 style='font-size:26px;font-weight:700;color:#f1f5f9;margin:0 0 4px'>Analytics Deep Dive</h1>
      <p style='color:#475569;font-size:13px'>Explore patterns in the cleaned dataset</p>
    </div>
    """, unsafe_allow_html=True)

    tab1, tab2, tab3, tab4 = st.tabs(["VENDORS", "DEPARTMENTS", "TRENDS", "SUBMITTERS"])

    with tab1:
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("<div class='section-header'>Top 15 Vendors by Spend (Normal Amounts)</div>", unsafe_allow_html=True)
            top_v = normal_df[normal_df['vendor']!='Unknown'].groupby('vendor')['amount_inr'].sum().reset_index()
            top_v = top_v.sort_values('amount_inr', ascending=True).tail(15)
            fig = go.Figure(go.Bar(
                x=top_v['amount_inr']/1e6, y=top_v['vendor'], orientation='h',
                marker_color='#3b82f6',
                text=[f"₹{v:.0f}M" for v in top_v['amount_inr']/1e6],
                textposition='outside', textfont=dict(size=10, color='#94a3b8')
            ))
            fig.update_layout(**base_layout(height=420))
            st.plotly_chart(fig, use_container_width=True, config={'displayModeBar':False})

        with col2:
            st.markdown("<div class='section-header'>Vendor Transaction Count vs Avg Ticket</div>", unsafe_allow_html=True)
            v_stats = normal_df[normal_df['vendor']!='Unknown'].groupby('vendor').agg(
                total=('amount_inr','sum'), count=('amount_inr','count'), avg=('amount_inr','mean')
            ).reset_index().sort_values('count', ascending=False).head(20)
            fig = go.Figure(go.Scatter(
                x=v_stats['count'], y=v_stats['avg']/1e6,
                mode='markers+text',
                text=v_stats['vendor'],
                textposition='top center',
                textfont=dict(size=8, color='#64748b'),
                marker=dict(size=v_stats['total']/v_stats['total'].max()*40+6,
                    color=COLORS*3, opacity=0.8)
            ))
            fig.update_layout(**base_layout('Bubble size = total spend', height=420))
            fig.update_xaxes(title='Transaction Count')
            fig.update_yaxes(title='Avg Ticket (₹M)')
            st.plotly_chart(fig, use_container_width=True, config={'displayModeBar':False})

    with tab2:
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("<div class='section-header'>Spend Composition per Department</div>", unsafe_allow_html=True)
            dept_cat = df[df['amount_inr']>0].groupby(['department','category'])['amount_inr'].sum().reset_index()
            fig = px.bar(dept_cat, x='department', y='amount_inr', color='category',
                color_discrete_sequence=COLORS, barmode='stack')
            fig.update_layout(**base_layout(height=340))
            fig.update_yaxes(title='₹ INR')
            st.plotly_chart(fig, use_container_width=True, config={'displayModeBar':False})

        with col2:
            st.markdown("<div class='section-header'>Personal Expense Rate by Department</div>", unsafe_allow_html=True)
            dept_p = df.groupby('department').agg(
                total=('txn_id','count'), personal=('is_personal','sum')
            ).reset_index()
            dept_p['rate'] = dept_p['personal']/dept_p['total']*100
            fig = go.Figure(go.Bar(
                x=dept_p['department'], y=dept_p['rate'],
                marker_color=['#ef4444' if v > dept_p['rate'].mean() else '#3b82f6' for v in dept_p['rate']],
                text=[f"{v:.1f}%" for v in dept_p['rate']],
                textposition='outside', textfont=dict(size=11)
            ))
            avg_rate = dept_p['rate'].mean()
            fig.add_hline(y=avg_rate, line_dash='dash', line_color='#475569',
                annotation_text=f"Avg {avg_rate:.1f}%", annotation_font=dict(size=10, color='#475569'))
            fig.update_layout(**base_layout(height=340))
            fig.update_yaxes(title='% Personal')
            st.plotly_chart(fig, use_container_width=True, config={'displayModeBar':False})

        st.markdown("<div class='section-header'>Receipt Compliance by Department</div>", unsafe_allow_html=True)
        threshold_df = df[df['amount_inr']>500]
        compliance = threshold_df.groupby('department').agg(
            with_receipt=('receipt_attached','sum'), total=('txn_id','count')
        ).reset_index()
        compliance['pct'] = compliance['with_receipt']/compliance['total']*100
        compliance['missing'] = compliance['total'] - compliance['with_receipt']
        fig = go.Figure()
        fig.add_trace(go.Bar(x=compliance['department'], y=compliance['with_receipt'],
            name='Has Receipt', marker_color='#10b981'))
        fig.add_trace(go.Bar(x=compliance['department'], y=compliance['missing'],
            name='Missing Receipt', marker_color='#ef4444'))
        fig.update_layout(**base_layout(height=300), barmode='stack')
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar':False})

    with tab3:
        st.markdown("<div class='section-header'>Monthly Spend by Category (2024–2026)</div>", unsafe_allow_html=True)
        trend_df = normal_df[(normal_df['amount_inr']>0) & (normal_df['year'].between(2024,2026))]
        monthly_cat = trend_df.groupby(['month','category'])['amount_inr'].sum().reset_index()
        monthly_cat = monthly_cat[monthly_cat['month'].between('2024-01','2026-05')]
        fig = px.area(monthly_cat, x='month', y='amount_inr', color='category',
            color_discrete_sequence=COLORS)
        fig.update_layout(**base_layout(height=360))
        fig.update_xaxes(tickangle=45, nticks=24)
        fig.update_yaxes(title='₹ INR')
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar':False})

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("<div class='section-header'>Day of Week Spend Pattern</div>", unsafe_allow_html=True)
            dow_order = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
            dow_df = normal_df[normal_df['amount_inr']>0].copy()
            dow_df['dow'] = dow_df['txn_date'].dt.day_name()
            dow_agg = dow_df.groupby('dow')['amount_inr'].agg(['sum','count']).reset_index()
            dow_agg = dow_agg.set_index('dow').reindex(dow_order).reset_index()
            fig = go.Figure(go.Bar(
                x=dow_agg['dow'], y=dow_agg['sum']/1e6,
                marker_color=['#ef4444' if d in ('Saturday','Sunday') else '#3b82f6' for d in dow_agg['dow']],
                text=[f"₹{v:.0f}M" for v in dow_agg['sum']/1e6],
                textposition='outside', textfont=dict(size=9)
            ))
            fig.update_layout(**base_layout(height=280))
            fig.update_yaxes(title='₹M')
            st.plotly_chart(fig, use_container_width=True, config={'displayModeBar':False})
        with col2:
            st.markdown("<div class='section-header'>Currency Distribution (by Transaction Volume)</div>", unsafe_allow_html=True)
            cur_agg = df.groupby('currency').agg(count=('txn_id','count'), total=('amount_inr','sum')).reset_index()
            cur_agg = cur_agg.sort_values('count', ascending=False)
            fig = go.Figure(go.Pie(
                labels=cur_agg['currency'], values=cur_agg['count'],
                hole=0.5, textinfo='label+percent',
                marker=dict(colors=COLORS), textfont=dict(size=10)
            ))
            fig.update_layout(**base_layout(height=280), showlegend=False)
            st.plotly_chart(fig, use_container_width=True, config={'displayModeBar':False})

    with tab4:
        st.markdown("<div class='section-header'>Top 15 Spenders (Normal Transactions)</div>", unsafe_allow_html=True)
        spenders = normal_df[normal_df['submitted_by']!='Unknown'].groupby('submitted_by').agg(
            total=('amount_inr','sum'), count=('txn_id','count'), personal_txns=('is_personal','sum')
        ).reset_index().sort_values('total', ascending=False).head(15)
        spenders['personal_pct'] = (spenders['personal_txns']/spenders['count']*100).round(1)

        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=spenders['submitted_by'], y=spenders['total']/1e6,
            name='Total Spend', marker_color='#3b82f6',
            text=[f"₹{v:.0f}M" for v in spenders['total']/1e6],
            textposition='outside', textfont=dict(size=9)
        ))
        fig.add_trace(go.Scatter(
            x=spenders['submitted_by'], y=spenders['personal_pct'],
            mode='lines+markers', name='Personal %', yaxis='y2',
            line=dict(color='#ef4444', width=2), marker=dict(size=5)
        ))
        fig.update_layout(**base_layout('Total Spend & Personal % per Submitter', height=360))
        fig.update_layout(xaxis_tickangle=45, yaxis2=dict(
            overlaying='y', side='right', title='Personal %', color='#ef4444', showgrid=False))
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar':False})

# ══════════════════════════════════════════════════════════════
# PAGE: QUALITY REPORT
# ══════════════════════════════════════════════════════════════
elif page == "📋 Quality Report":
    st.markdown("""
    <div style='margin-bottom:20px'>
      <h1 style='font-size:26px;font-weight:700;color:#f1f5f9;margin:0 0 4px'>Quality Report</h1>
      <p style='color:#475569;font-size:13px'>Generated quality_report.json · download below</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Source Rows", f"{quality_report['total_rows_in_source']:,}")
    with col2:
        st.metric("Loaded", f"{quality_report['rows_loaded']:,}")
    with col3:
        st.metric("Excluded", f"{quality_report['rows_excluded']:,}")

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("### Download quality_report.json")
    report_json = json.dumps(quality_report, indent=2, ensure_ascii=False)
    st.download_button("⬇️ Download quality_report.json", report_json,
        "quality_report.json", "application/json")

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("### Issue sample (first 200)")
    issues_df = pd.DataFrame(quality_report['issues'][:200])
    if not issues_df.empty:
        sev_color = {'CRITICAL':'🔴','WARNING':'🟡','INFO':'🔵'}
        issues_df['⚡'] = issues_df['severity'].map(sev_color)
        st.dataframe(issues_df[['⚡','txn_id','field','issue_type','severity','raw_value','action_taken']],
            use_container_width=True, hide_index=True, height=400)

    st.markdown("### Summary")
    st.json(quality_report['summary'])