"""ShopLane dashboard.  Run:  streamlit run app.py   (after python pipeline.py)"""
import pandas as pd
import streamlit as st

st.set_page_config(page_title="ShopLane dashboard", layout="wide")


@st.cache_data
def load() -> pd.DataFrame:
    return pd.read_csv("data/clean/orders_clean.csv", parse_dates=["order_date"])


df = load()
st.title("ShopLane orders dashboard")

st.sidebar.header("Filters")
cities = st.sidebar.multiselect("City", sorted(df["city"].unique()))
cats = st.sidebar.multiselect("Category", sorted(df["category"].unique()))
pays = st.sidebar.multiselect("Payment", sorted(df["payment"].unique()))
d0, d1 = df["order_date"].min().date(), df["order_date"].max().date()
dates = st.sidebar.date_input("Order date", (d0, d1), min_value=d0, max_value=d1)

view = df
if cities:
    view = view[view["city"].isin(cities)]
if cats:
    view = view[view["category"].isin(cats)]
if pays:
    view = view[view["payment"].isin(pays)]
if len(dates) == 2:
    view = view[view["order_date"].between(pd.Timestamp(dates[0]), pd.Timestamp(dates[1]))]

if view.empty:
    st.warning("No orders match these filters.")
    st.stop()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Orders", f"{len(view):,}")
c2.metric("Revenue (PKR)", f"{view['order_value'].sum():,.0f}")
c3.metric("Median order value (PKR)", f"{view['order_value'].median():,.0f}")
c4.metric("Average rating", f"{view['rating'].mean():.2f}", help=f"n = {view['rating'].notna().sum():,} rated orders")

left, right = st.columns(2)
with left:
    st.subheader("Revenue by category")
    st.bar_chart(view.groupby("category")["order_value"].sum())
    st.subheader("Orders per month")
    st.bar_chart(view.groupby(view["order_date"].dt.to_period("M").astype(str)).size())
with right:
    st.subheader("Average delivery days by city")
    st.bar_chart(view.groupby("city")["delivery_days"].mean())
    st.subheader("Average rating by delivery days")
    st.bar_chart(view.groupby("delivery_days")["rating"].mean())

with st.expander("Data-quality report"):
    try:
        st.markdown(open("outputs/quality_report.md", encoding="utf-8").read())
    except FileNotFoundError:
        st.info("Run python pipeline.py first.")
with st.expander("Key findings"):
    try:
        st.markdown(open("outputs/findings.md", encoding="utf-8").read())
    except FileNotFoundError:
        st.info("Run python analysis.py first.")
st.caption(f"Showing {len(view):,} of {len(df):,} orders")
