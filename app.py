import os
from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st

# =============================
# 页面基础设置
# =============================
st.set_page_config(
    page_title="底层资产跟踪",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =============================
# 品牌配置
# =============================
DATA_FILE = "data.xlsx"  # 如果你的 Excel 文件名不是这个，请改掉
DASHBOARD_TITLE = "底层资产跟踪"
WEBSITE_URL = "https://cian.app/"
TWITTER_URL = "https://x.com/CIAN_protocol"
CONTACT_HANDLE = "@pigupigudidi"

INTRO_TEXT = """
目前市场上有很多 USD 稳定币，也常常会存在一个“生息版本”（staked / savings / share-based），
并且这条收益流还可能进一步被包装进固定到期利率资产。

本网页统计了部分稳定币当前可穿透的底层资产构成。这些内容会作为 Cian 在 Bondify 中进行资产选择的重要参考，
希望为用户提供一个更安全、可追踪的投资环境。

若有疑问，或希望补充 / 更新追踪资产，欢迎联系 X & TG：@pigupigudidi
"""

# =============================
# 样式
# =============================
st.markdown("""
<style>
.block-container {
    padding-top: 1.8rem;
    padding-bottom: 2rem;
}

[data-testid="stMetric"] {
    background: #f7f8fa;
    border: 1px solid #eceef2;
    padding: 16px;
    border-radius: 16px;
}

.small-muted {
    color: #6b7280;
    font-size: 0.92rem;
    line-height: 1.6;
}

.section-title {
    font-size: 1.08rem;
    font-weight: 700;
    margin-bottom: 0.5rem;
}

.intro-box {
    background: #f8fafc;
    border: 1px solid #e5e7eb;
    padding: 18px 18px;
    border-radius: 16px;
    margin-top: 0.5rem;
    margin-bottom: 1rem;
    line-height: 1.8;
    color: #111827;
}

.contact-box {
    background: #ffffff;
    border: 1px dashed #d1d5db;
    padding: 12px 14px;
    border-radius: 12px;
    margin-top: 0.8rem;
    color: #374151;
    font-size: 0.95rem;
}
</style>
""", unsafe_allow_html=True)

# =============================
# 工具函数
# =============================
@st.cache_data(ttl=3600)
def get_sheet_names(path: str):
    return pd.ExcelFile(path).sheet_names

@st.cache_data(ttl=3600)
def read_sheet(path: str, sheet_name: str) -> pd.DataFrame:
    df = pd.read_excel(path, sheet_name=sheet_name)

    # 删除 Unnamed 列和全空列
    df = df.loc[:, ~df.columns.astype(str).str.startswith("Unnamed")]
    df = df.dropna(axis=1, how="all")

    # 统一列名
    rename_map = {}
    for col in df.columns:
        col_str = str(col).strip()
        col_lower = col_str.lower()

        if "price" in col_lower:
            rename_map[col] = "price"
        elif col_lower == "collateral amount":
            rename_map[col] = "collateral_amount"
        elif col_lower == "the collateral asset of market":
            rename_map[col] = "asset"

    df = df.rename(columns=rename_map)
    return df

def classify_sheet(df: pd.DataFrame) -> str:
    cols = {str(c).strip().lower() for c in df.columns}

    if "value" in cols and ("token" in cols or "name" in cols):
        return "value_table"

    if len(df.columns) == 1 and ("asset" in cols or "the collateral asset of market" in cols):
        return "asset_list"

    if "asset" in cols:
        return "asset_list"

    return "raw"

def format_num(x):
    try:
        x = float(x)
        if abs(x) >= 1_000_000_000:
            return f"{x / 1_000_000_000:.2f}B"
        if abs(x) >= 1_000_000:
            return f"{x / 1_000_000:.2f}M"
        if abs(x) >= 1_000:
            return f"{x / 1_000:.2f}K"
        return f"{x:,.2f}"
    except:
        return "-"

def get_file_updated_time(path: str) -> str:
    ts = os.path.getmtime(path)
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")

def choose_group_key(df: pd.DataFrame):
    candidates = []
    if "name" in df.columns:
        candidates.append("name")
    if "token" in df.columns:
        candidates.append("token")
    if "address" in df.columns:
        candidates.append("address")

    best_key = None
    best_non_null = -1
    for c in candidates:
        non_null = df[c].notna().sum()
        if non_null > best_non_null:
            best_non_null = non_null
            best_key = c
    return best_key

# =============================
# 页面头部
# =============================
left, right = st.columns([0.72, 0.28])

with left:
    st.title(DASHBOARD_TITLE)
    st.markdown(
        "<div class='small-muted'>由 Cian 提供的底层资产跟踪看板，用于辅助识别稳定币及其收益包装结构的底层资产构成。</div>",
        unsafe_allow_html=True
    )

with right:
    b1, b2 = st.columns(2)
    with b1:
        st.link_button("访问 Cian 官网", WEBSITE_URL, use_container_width=True)
    with b2:
        st.link_button("关注 CIAN Protocol X", TWITTER_URL, use_container_width=True)

st.markdown(
    f"<div class='intro-box'>{INTRO_TEXT.replace(chr(10), '<br>')}</div>",
    unsafe_allow_html=True
)

st.markdown(
    f"<div class='contact-box'>如需补充 / 更新追踪资产，欢迎联系：X & TG {CONTACT_HANDLE}</div>",
    unsafe_allow_html=True
)

st.markdown("---")

# =============================
# 侧边栏
# =============================
st.sidebar.header("看板控制台")

sheet_names = get_sheet_names(DATA_FILE)
selected_sheet = st.sidebar.selectbox("选择数据集", sheet_names)
top_n = st.sidebar.slider("展示前 N 项", min_value=5, max_value=20, value=10)
search_text = st.sidebar.text_input("搜索 token / name / address")

st.sidebar.caption(f"源文件更新时间：{get_file_updated_time(DATA_FILE)}")

if st.sidebar.button("刷新数据"):
    st.cache_data.clear()
    st.rerun()

# =============================
# 主体内容
# =============================
df = read_sheet(DATA_FILE, selected_sheet)
sheet_type = classify_sheet(df)

st.subheader(f"当前数据集：{selected_sheet}")

# -----------------------------
# 情况 1：标准 value 表
# -----------------------------
if sheet_type == "value_table":
    for col in ["amount", "price", "value", "collateral_amount"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # 搜索过滤
    if search_text:
        mask = pd.Series(False, index=df.index)
        for c in ["token", "name", "address"]:
            if c in df.columns:
                mask = mask | df[c].astype(str).str.contains(search_text, case=False, na=False)
        df = df[mask].copy()

    total_value = float(df["value"].sum(skipna=True)) if "value" in df.columns else 0
    total_rows = int(len(df))
    unique_tokens = int(df["token"].nunique()) if "token" in df.columns else 0

    group_key = choose_group_key(df)
    grouped = pd.DataFrame()
    top_item_name, top_item_value, top1_pct = "-", 0.0, 0.0

    if group_key and "value" in df.columns:
        grouped = (
            df.groupby(group_key, dropna=True, as_index=False)["value"]
            .sum()
            .sort_values("value", ascending=False)
        )
        if not grouped.empty:
            top_item_name = str(grouped.iloc[0][group_key])
            top_item_value = float(grouped.iloc[0]["value"])
            top1_pct = (top_item_value / total_value * 100) if total_value else 0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("总价值", format_num(total_value))
    m2.metric("数据行数", f"{total_rows:,}")
    m3.metric("唯一 Token 数", f"{unique_tokens:,}")
    m4.metric("Top 1 集中度", f"{top1_pct:.1f}%")

    tab1, tab2, tab3 = st.tabs(["总览", "图表", "原始数据"])

    with tab1:
        c1, c2 = st.columns([0.65, 0.35])

        with c1:
            st.markdown("<div class='section-title'>前列持仓</div>", unsafe_allow_html=True)

            if not grouped.empty:
                chart_df = grouped.head(top_n).sort_values("value", ascending=True)
                fig = px.bar(
                    chart_df,
                    x="value",
                    y=group_key,
                    orientation="h",
                    text="value",
                )
                fig.update_traces(texttemplate="%{text:,.2s}", textposition="outside")
                fig.update_layout(
                    height=430,
                    margin=dict(l=10, r=10, t=10, b=10),
                    xaxis_title="Value",
                    yaxis_title="",
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("当前 sheet 中没有可用于绘图的 value 数据。")

        with c2:
            st.markdown("<div class='section-title'>摘要</div>", unsafe_allow_html=True)
            st.write(f"**主要分组字段：** `{group_key or 'N/A'}`")
            st.write(f"**Top holding：** {top_item_name}")
            st.write(f"**Top holding value：** {format_num(top_item_value)}")
            st.write(f"**源文件更新时间：** {get_file_updated_time(DATA_FILE)}")

            if "web" in df.columns:
                links = [x for x in df["web"].dropna().astype(str).unique().tolist() if x.startswith("http")]
                if links:
                    st.write("**参考链接**")
                    for link in links[:5]:
                        st.markdown(f"- [Source]({link})")

    with tab2:
        c1, c2 = st.columns(2)

        with c1:
            st.markdown("<div class='section-title'>组成占比</div>", unsafe_allow_html=True)
            if not grouped.empty:
                pie_df = grouped.head(top_n).copy()
                fig2 = px.pie(pie_df, names=group_key, values="value", hole=0.45)
                fig2.update_layout(height=420, margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.info("当前没有可用的占比图数据。")

        with c2:
            st.markdown("<div class='section-title'>Value 分布</div>", unsafe_allow_html=True)
            if "value" in df.columns and df["value"].notna().sum() > 0:
                hist_df = df[df["value"].notna()].copy()
                fig3 = px.histogram(hist_df, x="value", nbins=20)
                fig3.update_layout(height=420, margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(fig3, use_container_width=True)
            else:
                st.info("当前没有可用的 value 分布数据。")

    with tab3:
        st.markdown("<div class='section-title'>原始数据</div>", unsafe_allow_html=True)

        selected_cols = st.multiselect(
            "选择显示列",
            options=list(df.columns),
            default=list(df.columns)
        )

        display_df = df[selected_cols].copy() if selected_cols else df.copy()
        st.dataframe(display_df, use_container_width=True)

        csv = display_df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "下载 CSV",
            data=csv,
            file_name=f"{selected_sheet}.csv",
            mime="text/csv"
        )

# -----------------------------
# 情况 2：资产列表型 sheet
# -----------------------------
elif sheet_type == "asset_list":
    asset_col = "asset" if "asset" in df.columns else df.columns[0]

    assets = df[asset_col].dropna().astype(str).str.strip()
    if search_text:
        assets = assets[assets.str.contains(search_text, case=False, na=False)]

    assets = assets[assets != ""].drop_duplicates().sort_values()

    m1, m2 = st.columns(2)
    m1.metric("资产数量", f"{assets.nunique():,}")
    m2.metric("源文件更新时间", get_file_updated_time(DATA_FILE))

    tab1, tab2 = st.tabs(["资产列表", "原始数据"])

    with tab1:
        st.dataframe(pd.DataFrame({"asset": assets}), use_container_width=True)

    with tab2:
        st.dataframe(df, use_container_width=True)

# -----------------------------
# 情况 3：兜底显示 raw data
# -----------------------------
else:
    st.info("这个 sheet 目前不符合标准 reserve table 结构，暂时以原始数据形式展示。")
    st.dataframe(df, use_container_width=True)
