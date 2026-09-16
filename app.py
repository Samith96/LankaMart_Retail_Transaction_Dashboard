import pandas as pd
import plotly.express as px
import streamlit as st

data = "CIT308_LankaMart_Retail_Transactions.csv"

st.set_page_config(page_title="LankaMart Performance Dashboard", layout="wide")

#data loading

@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)

#data quality handling

    before = len(df)
    df = df.drop_duplicates()
    removed_duplicates = before - len(df)
 
    df["order_date"] = pd.to_datetime(df["order_date"])

    df["rating_missing"] = df["customer_rating"].isna()

    df["promotion"] = df["promotion"].fillna("No Promotion")

    df["product_category"] = df["product_category"].replace({"electronic": "Electronics"})

    df["profit_check_diff"] = df["profit_lkr"] - (df["revenue_lkr"] - df["cost_lkr"])


# Calculated fields

    df["profit_margin"] = df["profit_lkr"] / df["revenue_lkr"]
    df["order_month"] = df["order_date"].dt.to_period("M").astype(str)
 
    max_days = int(df["delivery_days"].max())
    df["delivery_band"] = pd.cut(
        df["delivery_days"],
        bins=[-1, 2, 5, max(max_days, 6)],
        labels=["Fast (0-2 days)", "Standard (3-5 days)", "Slow (6+ days)"],
    )
 
    df.attrs["removed_duplicates"] = removed_duplicates
    return df
 
 
df = load_data(data)

#  SIDEBAR FILTERS

st.sidebar.header("Filters")
 
min_date, max_date = df["order_date"].min().date(), df["order_date"].max().date()
date_range = st.sidebar.date_input(
    "Order date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_date, max_date
 
all_provinces = sorted(df["province"].unique())
provinces = st.sidebar.multiselect("Province", all_provinces, default=all_provinces)
 
all_channels = sorted(df["sales_channel"].unique())
channels = st.sidebar.multiselect("Sales channel", all_channels, default=all_channels)
 
all_segments = sorted(df["customer_segment"].unique())
segments = st.sidebar.multiselect("Customer segment", all_segments, default=all_segments)
 
if st.sidebar.button("Reset all filters"):
    st.rerun()

#  APPLY FILTERS (drives every KPI, chart and table below)

mask = (
    (df["order_date"].dt.date >= start_date)
    & (df["order_date"].dt.date <= end_date)
    & (df["province"].isin(provinces))
    & (df["sales_channel"].isin(channels))
    & (df["customer_segment"].isin(segments))
)
fdf = df[mask].copy()
 
st.title("LankaMart Retail Performance Dashboard")
st.caption(
    f"Showing {len(fdf):,} of {len(df):,} order lines "
    f"({start_date} to {end_date})"
)
 
if fdf.empty:
    st.warning("No records match the current filter selection. Adjust the filters in the sidebar.")
    st.stop()

# KPI INDICATORS

total_revenue = fdf["revenue_lkr"].sum()
total_profit = fdf["profit_lkr"].sum()
profit_margin = total_profit / total_revenue if total_revenue else 0
return_rate = (fdf["returned"] == "Yes").mean()
 
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Revenue", f"LKR {total_revenue:,.0f}")
k2.metric("Total Profit", f"LKR {total_profit:,.0f}")
k3.metric("Profit Margin", f"{profit_margin:.1%}")
k4.metric("Return Rate", f"{return_rate:.1%}")
 
st.divider()

# CHARTS

row1_col1, row1_col2 = st.columns(2)

with row1_col1:
    trend = fdf.groupby("order_month", as_index=False)[["revenue_lkr", "profit_lkr"]].sum()
    trend = trend.sort_values("order_month")
    fig_trend = px.line(
        trend,
        x="order_month",
        y=["revenue_lkr", "profit_lkr"],
        markers=True,
        title="Monthly Revenue and Profit (LKR)",
        labels={"order_month": "Month", "value": "LKR", "variable": "Metric"},
    )
    st.plotly_chart(fig_trend, use_container_width=True)

with row1_col2:
    cat = fdf.groupby("product_category", as_index=False)["profit_lkr"].sum().sort_values(
        "profit_lkr", ascending=False
    )
    fig_cat = px.bar(
        cat,
        x="product_category",
        y="profit_lkr",
        title="Total Profit by Product Category (LKR)",
        labels={"product_category": "Product Category", "profit_lkr": "Profit (LKR)"},
        text_auto=".2s",
    )
    st.plotly_chart(fig_cat, use_container_width=True)
 
row2_col1, row2_col2 = st.columns(2)

with row2_col1:
    prov = fdf.groupby("province", as_index=False)["revenue_lkr"].sum().sort_values(
        "revenue_lkr", ascending=False
    )
    fig_prov = px.bar(
        prov,
        x="revenue_lkr",
        y="province",
        orientation="h",
        title="Total Revenue by Province (LKR)",
        labels={"province": "Province", "revenue_lkr": "Revenue (LKR)"},
        text_auto=".2s",
    )
    st.plotly_chart(fig_prov, use_container_width=True)

# 5d. Relationship / distribution view - average rating by delivery band
with row2_col2:
    rating_df = fdf.dropna(subset=["customer_rating"])
    band_avg = (
        rating_df.groupby("delivery_band", observed=True)["customer_rating"]
        .mean()
        .reset_index()
    )
    band_order = ["Fast (0-2 days)", "Standard (3-5 days)", "Slow (6+ days)"]
    band_avg["delivery_band"] = pd.Categorical(band_avg["delivery_band"], categories=band_order, ordered=True)
    band_avg = band_avg.sort_values("delivery_band")

    fig_band = px.bar(
        band_avg,
        x="delivery_band",
        y="customer_rating",
        color="delivery_band",
        title="Average Customer Rating by Delivery Speed",
        labels={"delivery_band": "Delivery Band", "customer_rating": "Average Rating (1-5)"},
        text_auto=".2f",
    )
    fig_band.update_layout(showlegend=False, yaxis_range=[0, 5])
    st.plotly_chart(fig_band, use_container_width=True)

return_by_channel = (
    fdf.groupby("sales_channel")["returned"]
    .apply(lambda s: (s == "Yes").mean())
    .reset_index(name="return_rate")
    .sort_values("return_rate", ascending=False)
)
fig_returns = px.bar(
    return_by_channel,
    x="sales_channel",
    y="return_rate",
    title="Return Rate by Sales Channel",
    labels={"sales_channel": "Sales Channel", "return_rate": "Return Rate"},
)
fig_returns.update_yaxes(tickformat=".0%")
st.plotly_chart(fig_returns, use_container_width=True)
 
st.divider()

#  DETAILED TABLE -the records behind the current selection

st.subheader("Detailed records for current selection")
display_cols = [
    "order_id", "order_date", "province", "city", "sales_channel",
    "customer_segment", "product_category", "product_name", "units",
    "revenue_lkr", "profit_lkr", "profit_margin", "delivery_days",
    "delivery_band", "customer_rating", "returned", "promotion",
]
st.dataframe(
    fdf[display_cols].sort_values("order_date", ascending=False),
    use_container_width=True,
    height=300,
)

#  INSIGHTS PANEL  for computed live from the filtered data

st.subheader("Key Insights")
 
top_province = prov.iloc[0]
top_category = cat.iloc[0]
worst_channel_returns = return_by_channel.iloc[0]
avg_rating = fdf["customer_rating"].mean()
 
st.markdown(
    f"""
- **{top_province['province']}** is the leading province in the current selection,
  generating **LKR {top_province['revenue_lkr']:,.0f}** in revenue.
- **{top_category['product_category']}** contributes the most profit
  (**LKR {top_category['profit_lkr']:,.0f}**) among product categories shown.
- **{worst_channel_returns['sales_channel']}** has the highest return rate
  at **{worst_channel_returns['return_rate']:.1%}** among the sales channels shown.
- Average customer rating across rated orders in this selection is
  **{avg_rating:.2f} / 5** ({fdf['rating_missing'].sum()} of {len(fdf)} orders have no rating).
"""
)

#  DATA QUALITY NOTES

with st.expander("Data quality notes for reference"):
    st.write(f"Duplicate rows removed on load: {df.attrs.get('removed_duplicates', 0)}")
    st.write(f"Rows where profit_lkr != revenue_lkr - cost_lkr: {(df['profit_check_diff'] != 0).sum()}")
    st.write(f"Missing customer_rating values (full dataset): {df['customer_rating'].isna().sum()}")
    st.write(f"Missing promotion values before fill (full dataset): {(df['promotion'] == 'No Promotion').sum()} rows set to 'No Promotion'")
    
