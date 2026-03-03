import pandas as pd
import streamlit as st
import plotly.express as px

st.set_page_config(page_title="Asset Dashboard", layout="wide")

DATA_FILE = "data.xlsx"

@st.cache_data(ttl=3600)  # 每小时自动重新读一次数据（后面接云端数据时更有用）
def load_excel(path: str):
    xls = pd.ExcelFile(path)
    return xls.sheet_names

def read_sheet(path: str, sheet: str) -> pd.DataFrame:
    df = pd.read_excel(path, sheet_name=sheet)

    # 清理：去掉 Unnamed 列、全空列
    df = df.loc[:, ~df.columns.astype(str).str.startswith("Unnamed")]
    df = df.dropna(axis=1, how="all")

    # 统一列名（把 price（usde）这种列也统一成 price）
    rename_map = {}
    for c in df.columns:
        c_str = str(c).strip()
        if "price" in c_str.lower():
            rename_map[c] = "price"
        if c_str.lower() == "collateral amount":
            rename_map[c] = "collateral_amount"
    df = df.rename(columns=rename_map)

    return df

def is_value_table(df: pd.DataFrame) -> bool:
    cols = set([str(c).strip().lower() for c in df.columns])
    return ("value" in cols) and (("token" in cols) or ("name" in cols))

st.title("📊 Excel Asset Dashboard")

if not st.sidebar.button("🔄 Refresh now"):
    pass
else:
    st.cache_data.clear()

# 左侧：选择 sheet
sheets = load_excel(DATA_FILE)
sheet = st.sidebar.selectbox("Select sheet", sheets)

df = read_sheet(DATA_FILE, sheet)

st.subheader(f"Sheet: {sheet}")

# 情况 A：只有一列“资产列表”的 sheet
if df.shape[1] == 1 and ("collateral" in str(df.columns[0]).lower() or "asset" in str(df.columns[0]).lower()):
    colname = df.columns[0]
    assets = df[colname].dropna().astype(str).str.strip()
    assets = assets[assets != ""]
    st.metric("Count", int(assets.nunique()))
    st.dataframe(assets.drop_duplicates().sort_values().reset_index(drop=True), use_container_width=True)
    st.stop()

# 情况 B：有 value 的明细表（你的 cusd/iusd/usd3/wsrusd 基本是这类）
if is_value_table(df):
    # 数值列转成数字
    for c in ["amount", "price", "value", "collateral_amount"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    total_value = float(df["value"].sum(skipna=True)) if "value" in df.columns else 0.0
    n_rows = int(df.shape[0])

    # 找 top token/name
    group_key = "name" if "name" in df.columns else ("token" if "token" in df.columns else None)
    top_label, top_val = "-", 0.0
    if group_key:
        g = df.groupby(group_key, dropna=True)["value"].sum().sort_values(ascending=False)
        if len(g) > 0:
            top_label = str(g.index[0])
            top_val = float(g.iloc[0])

    c1, c2, c3 = st.columns(3)
    c1.metric("Total value", f"{total_value:,.2f}")
    c2.metric("Rows", f"{n_rows:,}")
    c3.metric("Top item value", f"{top_val:,.2f}", help=top_label)

    st.divider()

    # 图表：Top 15 占比
    if group_key:
        g = df.groupby(group_key, dropna=True)["value"].sum().sort_values(ascending=False).head(15).reset_index()
        fig = px.bar(g, x="value", y=group_key, orientation="h", title="Top 15 by value")
        st.plotly_chart(fig, use_container_width=True)

    # 明细表
    st.dataframe(df, use_container_width=True)

else:
    # 兜底：直接展示原表
    st.info("This sheet doesn't look like a value table. Showing raw data.")
    st.dataframe(df, use_container_width=True)