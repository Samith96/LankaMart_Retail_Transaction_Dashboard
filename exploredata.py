import pandas as pd
data = "CIT308_LankaMart_Retail_Transactions.csv"
df = pd.read_csv(data)

#set data types and shape of the dataset
print("=" * 70)
print("SHAPE AND TYPES")
print("=" * 70)
print(f"Rows: {df.shape[0]}, Columns: {df.shape[1]}")
print(df.dtypes)

#check missing values

print("\n" + "=" * 70)
print("MISSING VALUES PER COLUMN")
print("=" * 70)
print(df.isnull().sum()[df.isnull().sum() > 0])

#check duplicates

print("\n" + "=" * 70)
print("DUPLICATE ROWS")
print("=" * 70)
print(f"Exact duplicate rows: {df.duplicated().sum()}")

#check outliers and negative values

print("\n" + "=" * 70)
print("NUMERIC RANGES (sanity check for negatives / outliers)")
print("=" * 70)
numeric_cols = ["units", "unit_price_lkr", "discount_pct", "revenue_lkr",
                 "cost_lkr", "profit_lkr", "delivery_days", "customer_rating"]
print(df[numeric_cols].describe())

#

print("\n" + "=" * 70)
print("LOGICAL CONSISTENCY: profit_lkr should equal revenue_lkr - cost_lkr")
print("=" * 70)
diff = df["profit_lkr"] - (df["revenue_lkr"] - df["cost_lkr"])
print(f"Rows where this does NOT hold: {(diff != 0).sum()}")

#check categorical value counts

print("\n" + "=" * 70)
print("CATEGORICAL VALUE COUNTS")
print("=" * 70)
for col in ["province", "sales_channel", "customer_segment", "product_category",
            "payment_method", "returned", "promotion"]:
    print(f"\n--- {col} ---")
    print(df[col].value_counts(dropna=False))

#check data inconsistencies

print("\n" + "=" * 70)
print("NOTE: check product_category above for inconsistent labels")
print("=" * 70)

#check date ranges

print("\n" + "=" * 70)
print("DATE RANGE")
print("=" * 70)
dates = pd.to_datetime(df["order_date"])
print(f"From {dates.min().date()} to {dates.max().date()}")