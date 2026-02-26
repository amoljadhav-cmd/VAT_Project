# ===================== IMPORTS =====================
import streamlit as st
import pandas as pd
import plotly.express as px

# ===================== PAGE CONFIG =====================
st.set_page_config(
    page_title="Sales Dashboard",
    layout="wide"
)

# ===================== HEADER =====================
st.title("📊 Sales Dashboard")

# ===================== FILE PATH =====================
FILE_PATH = r"C:\Users\Amol.Jadhav\Downloads\Financial Sample.xlsx"

# ===================== LOAD DATA =====================
@st.cache_data(show_spinner=False)
def load_data(path):
    return pd.read_excel(path, engine="openpyxl")

try:
    df = load_data(FILE_PATH)
    
except Exception as e:
    st.error(f"❌ Error loading Excel file:\n{e}")
    st.stop()

df.columns = [str(c).strip() for c in df.columns]

# ===================== AUTO-DETECT COLUMNS =====================
def norm(c):
    return str(c).lower().replace("_", " ").strip()

def find_col(candidates, contains=None):
    for c in df.columns:
        if norm(c) in [norm(x) for x in candidates]:
            return c
    if contains:
        for c in df.columns:
            if any(k in norm(c) for k in contains):
                return c
    return None

sales_col   = find_col(
    ["Sales", "Sales Amount", "Revenue", "Amount"],
    contains=["sale", "revenue", "amount"]
)

profit_col  = find_col(
    ["Profit", "Net Profit", "Gross Profit"],
    contains=["profit"]
)

segment_col = find_col(["Segment"], contains=["segment"])
country_col = find_col(["Country"], contains=["country", "region"])
product_col = find_col(["Product"], contains=["product", "item"])
date_col    = find_col(["Date"], contains=["date"])
year_col    = find_col(["Year"], contains=["year", "fy"])

if date_col:
    df[date_col] = pd.to_datetime(df[date_col], errors="coerce")

if not year_col and date_col:
    df["_Year"] = df[date_col].dt.year
    year_col = "_Year"

# ===================== SIDEBAR FILTERS =====================
st.sidebar.markdown("### 🔍 Filters (Charts only)")

def safe_vals(col):
    return sorted(df[col].dropna().unique()) if col else []

seg_sel = st.sidebar.multiselect("Segment", safe_vals(segment_col), default=safe_vals(segment_col))
cty_sel = st.sidebar.multiselect("Country", safe_vals(country_col), default=safe_vals(country_col))
prd_sel = st.sidebar.multiselect("Product", safe_vals(product_col), default=safe_vals(product_col))
yr_sel  = st.sidebar.multiselect("Year", safe_vals(year_col), default=safe_vals(year_col))

# Filtered dataframe (FOR CHARTS ONLY)
fdf = df.copy()
if segment_col and seg_sel:
    fdf = fdf[fdf[segment_col].isin(seg_sel)]
if country_col and cty_sel:
    fdf = fdf[fdf[country_col].isin(cty_sel)]
if product_col and prd_sel:
    fdf = fdf[fdf[product_col].isin(prd_sel)]
if year_col and yr_sel:
    fdf = fdf[fdf[year_col].isin(yr_sel)]

# ===================== KPI STYLE =====================
st.markdown("""
<style>
.kpi-label {
    font-size: 22px;
    font-weight: 600;
    color: #374151;
}
.kpi-value {
    font-size: 54px;
    font-weight: 900;
    color: #111827;
    line-height: 1.1;
    white-space: nowrap;
}
</style>
""", unsafe_allow_html=True)

# ===================== KPI CALCULATION (IGNORE FILTERS) =====================
total_sales  = df[sales_col].sum()  if sales_col  else 0
total_profit = df[profit_col].sum() if profit_col else 0

def to_millions(x):
    return f"${x/1_000_000:,.1f}M"

# ===================== KPI RENDER =====================
st.markdown("### 📌 Key Metrics")
k1, k2 = st.columns(2)

with k1:
    st.markdown('<div class="kpi-label">Total Sales</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="kpi-value">{to_millions(total_sales)}</div>', unsafe_allow_html=True)

with k2:
    st.markdown('<div class="kpi-label">Total Profit</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="kpi-value">{to_millions(total_profit)}</div>', unsafe_allow_html=True)

# ===================== DASHBOARD OVERVIEW =====================
st.markdown("### 📈 Dashboard Overview")

r1c1, r1c2, r1c3 = st.columns([2,2,2])
r2c1, r2c2 = st.columns([3,2])

# -------- Sales by Product --------
with r1c1:
    st.markdown("#### Sales by Product")
    if sales_col and product_col:
        g = fdf.groupby(product_col, as_index=False)[sales_col].sum()
        st.bar_chart(g, x=product_col, y=sales_col)

# -------- Profit by Country --------
with r1c2:
    st.markdown("#### Profit by Country (Top 10)")
    if profit_col and country_col:
        g = fdf.groupby(country_col, as_index=False)[profit_col].sum().nlargest(10, profit_col)
        st.bar_chart(g, x=country_col, y=profit_col)

# -------- Opportunity Count --------
with r1c3:
    st.markdown("#### Opportunity Count (Sales > 0)")
    if sales_col and segment_col:
        tmp = fdf.copy()
        tmp["_opp"] = (tmp[sales_col] > 0).astype(int)
        g = tmp.groupby(segment_col, as_index=False)["_opp"].sum()
        st.bar_chart(g, x=segment_col, y="_opp")

# -------- Monthly Trend --------
with r2c1:
    st.markdown("#### Monthly Sales Trend")
    if sales_col and date_col:
        tmp = fdf.dropna(subset=[date_col]).copy()
        tmp["_YM"] = tmp[date_col].dt.to_period("M").dt.to_timestamp()
        g = tmp.groupby("_YM", as_index=False)[sales_col].sum()
        st.line_chart(g, x="_YM", y=sales_col)

# -------- Revenue by Country --------
with r2c2:
    st.markdown("#### Revenue by Country")
    if sales_col and country_col:
        g = fdf.groupby(country_col, as_index=False)[sales_col].sum()
        st.bar_chart(g, x=country_col, y=sales_col)

# ===================== PIE & DONUT =====================
st.markdown("### 🥧 Pie & Donut Charts")

p1, p2 = st.columns(2)

with p1:
    st.markdown("#### Revenue Share by Product")
    if sales_col and product_col:
        pie_df = fdf.groupby(product_col, as_index=False)[sales_col].sum()
        fig = px.pie(pie_df, names=product_col, values=sales_col)
        st.plotly_chart(fig, use_container_width=True)

with p2:
    st.markdown("#### Profit Contribution by Country")
    if profit_col and country_col:
        pie_df = fdf.groupby(country_col, as_index=False)[profit_col].sum()
        fig = px.pie(pie_df, names=country_col, values=profit_col, hole=0.5)
        st.plotly_chart(fig, use_container_width=True)

# ===================== DATA PREVIEW =====================
st.markdown("### 📄 Data Preview")
st.dataframe(fdf.head(500), use_container_width=True)

# ===================== END OF FILE =====================