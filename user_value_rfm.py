import numpy as np
import pandas as pd

df = pd.read_csv("cleaned_events.csv", low_memory=False)
df["event_dt"] = pd.to_datetime(df["eventTime"], unit="ms", utc=True)

# نرخ‌های فرضی قابل تنظیم برای مدل ارزش‌گذاری ریالی (بر حسب ریال)
RATE_PER_MB = 50.0
RATE_PER_AD_VIEW = 20.0
RATE_PER_AD_CLICK = 500.0

# شناسایی کاربر در هر رویداد
actor = pd.Series(index=df.index, dtype="float64")
m1 = df["messageType"] == 1
m2 = df["messageType"] == 2
m3 = df["messageType"] == 3
m4 = df["messageType"] == 4
m5 = df["messageType"] == 5

actor.loc[m1] = df.loc[m1, "senderUserId"]
actor.loc[m2 | m4 | m5] = df.loc[m2 | m4 | m5, "userId"]
actor.loc[m3] = df.loc[m3, "callerUserId"]
df["user_id"] = actor

# جدول پایه کاربران یکتا
all_users = pd.DataFrame({"user_id": sorted(df["user_id"].dropna().unique())})

# آخرین زمان فعالیت هر کاربر برای Recency
last_seen = df.dropna(subset=["user_id"]).groupby("user_id")["event_dt"].max()
ref_time = df["event_dt"].max()
recency_days = ((ref_time - last_seen).dt.total_seconds() / 86400.0).rename("recency_days")
recency_days.index.name = "user_id"

# فراوانی تعامل (پیام، دانلود، تماس، تبلیغ) و تفکیک هر کدام
def grp_count(mask, col, out_name):
    s = df.loc[mask].groupby(col).size().rename(out_name)
    s.index.name = "user_id"
    return s

freq_events = grp_count(m1 | m2 | m3 | m4, "user_id", "frequency")
msg_cnt = grp_count(m1, "senderUserId", "msg_count")
dl_cnt = grp_count(m2, "userId", "dl_count")
call_cnt = grp_count(m3, "callerUserId", "call_count")

# درآمدهای مستقیم و غیرمستقیم هر کاربر
prem_rev = df.loc[m5].groupby("userId")["amount"].sum().rename("prem_revenue")
prem_rev.index.name = "user_id"

dl_bytes = df.loc[m2].groupby("userId")["bytes"].sum()
traffic_rev = ((dl_bytes / (1024 ** 2)) * RATE_PER_MB).rename("traffic_revenue")
traffic_rev.index.name = "user_id"

ad_views_u = df.loc[m4 & (df["event"] == "view")].groupby("userId").size()
ad_clicks_u = df.loc[m4 & (df["event"] == "click")].groupby("userId").size()
ad_rev = (
    ad_views_u.reindex(all_users["user_id"], fill_value=0) * RATE_PER_AD_VIEW
    + ad_clicks_u.reindex(all_users["user_id"], fill_value=0) * RATE_PER_AD_CLICK
).rename("ad_revenue")
ad_rev.index.name = "user_id"

users_df = all_users
for s in [recency_days, freq_events, msg_cnt, dl_cnt, call_cnt, prem_rev, traffic_rev, ad_rev]:
    users_df = users_df.merge(s, on="user_id", how="left")

for col in ["frequency", "msg_count", "dl_count", "call_count", "prem_revenue", "traffic_revenue", "ad_revenue"]:
    users_df[col] = users_df[col].fillna(0)
users_df["recency_days"] = users_df["recency_days"].fillna(users_df["recency_days"].max())

users_df["total_revenue"] = (
    users_df["prem_revenue"] + users_df["traffic_revenue"] + users_df["ad_revenue"]
)

# امتیازدهی RFM (امتیاز ۱ تا ۳؛ Recency کمتر یعنی تازه‌تر -> امتیاز بیشتر)
users_df["r_score"] = pd.qcut(users_df["recency_days"], q=3, labels=[3, 2, 1]).astype(int)
users_df["f_score"] = pd.qcut(
    users_df["frequency"].rank(method="first"), q=3, labels=[1, 2, 3]
).astype(int)
users_df["m_score"] = pd.qcut(
    users_df["total_revenue"].rank(method="first"), q=3, labels=[1, 2, 3]
).astype(int)
users_df["rfm_score"] = users_df["r_score"] + users_df["f_score"] + users_df["m_score"]

conditions = [
    users_df["rfm_score"] >= 8,
    (users_df["m_score"] == 3) & (users_df["r_score"] >= 2),
    (users_df["f_score"] == 3) & (users_df["m_score"] <= 2),
    users_df["r_score"] == 1,
]
choices = [
    "VIP / Champions",
    "High Value Active",
    "Engaged Non-Spenders",
    "At Risk / Churning",
]
users_df["segment"] = np.select(conditions, choices, default="Casual / Standard")

# محاسبه ARPU کل در بازه ۶ ماهه و میانگین ماهانه
total_users_n = len(users_df)
arpu_period_direct = users_df["prem_revenue"].sum() / total_users_n
arpu_period_total = users_df["total_revenue"].sum() / total_users_n
arpu_monthly_total = arpu_period_total / 6.0

print("=== ARPU SUMMARY (Rial) ===")
print(f"Total Users: {total_users_n:,}")
print(f"ARPU (6-Month Direct Premium Only): {arpu_period_direct:,.2f}")
print(f"ARPU (6-Month Total Modeled Revenue): {arpu_period_total:,.2f}")
print(f"Approx Monthly ARPU (Total Modeled): {arpu_monthly_total:,.2f}")

print("\n=== REVENUE BREAKDOWN (Rial) ===")
print(f"Premium: {users_df['prem_revenue'].sum():,.0f}")
print(f"Traffic: {users_df['traffic_revenue'].sum():,.0f}")
print(f"Ads:     {users_df['ad_revenue'].sum():,.0f}")
print(f"Total:   {users_df['total_revenue'].sum():,.0f}")

print("\n=== USER SEGMENTS ===")
seg_summary = users_df.groupby("segment").agg(
    users=("user_id", "count"),
    avg_freq=("frequency", "mean"),
    avg_total_rev=("total_revenue", "mean"),
    total_rev=("total_revenue", "sum"),
)
print(seg_summary.round(2))

users_df.to_csv("user_value_rfm.csv", index=False)
print("\nSaved user_value_rfm.csv successfully.")

