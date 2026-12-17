import os
import pandas as pd
import matplotlib.pyplot as plt

os.makedirs("charts", exist_ok=True)

events = pd.read_csv("cleaned_events.csv", low_memory=False)
users = pd.read_csv("user_value_rfm.csv")

events["event_dt"] = pd.to_datetime(events["eventTime"], unit="ms", utc=True)
events["event_date"] = events["event_dt"].dt.date

# ۱. محاسبه همبستگی بین شاخص‌های کاربری
cols = ["frequency", "msg_count", "dl_count", "call_count", "prem_revenue", "traffic_revenue", "ad_revenue", "total_revenue"]
corr_pearson = users[cols].corr(method="pearson")
corr_spearman = users[cols].corr(method="spearman")

print("=== CORRELATION WITH PREMIUM REVENUE (Spearman) ===")
print(corr_spearman["prem_revenue"].sort_values(ascending=False).round(4))

print("\n=== CORRELATION MATRIX (Pearson) ===")
print(corr_pearson.round(3))

# ۲. نمودار ۱: درآمد کل و تعداد کاربران به تفکیک سگمنت RFM
seg = users.groupby("segment").agg(
    users=("user_id", "count"),
    total_rev=("total_revenue", "sum")
).sort_values("total_rev", ascending=True)

fig, ax = plt.subplots(figsize=(9, 4.8))
bars = ax.barh(seg.index, seg["total_rev"] / 1e9, color="#2b6cb0")
ax.set_xlabel("Total Revenue (Billion Rials)")
ax.set_title("Total Modeled Revenue by RFM Segment")
for bar, u_cnt in zip(bars, seg["users"]):
    w = bar.get_width()
    ax.text(w + 0.05, bar.get_y() + bar.get_height()/2, f"{w:.2f}B ({u_cnt} users)", va="center", fontsize=9)
plt.tight_layout()
plt.savefig("charts/1_revenue_by_segment.png", dpi=150)
plt.close()

# ۳. نمودار ۲: روند روزانه فعالیت‌ها (پیام، دانلود، تماس، تبلیغ)
daily = events.groupby(["event_date", "messageType"]).size().unstack(fill_value=0)
daily.columns = [f"Type {c}" for c in daily.columns]
rename_map = {
    "Type 1": "Messages",
    "Type 2": "Media Downloads",
    "Type 3": "Calls",
    "Type 4": "Ad Events",
    "Type 5": "Premium",
}
daily = daily.rename(columns=rename_map)

fig, ax = plt.subplots(figsize=(11, 5))
for col in ["Messages", "Media Downloads", "Ad Events", "Calls", "Premium"]:
    if col in daily.columns:
        daily[col].rolling(7).mean().plot(ax=ax, label=f"{col} (7d avg)", linewidth=1.8)
ax.set_title("Daily Event Volume (7-Day Moving Average)")
ax.set_xlabel("Date")
ax.set_ylabel("Events / Day")
ax.legend()
plt.tight_layout()
plt.savefig("charts/2_daily_events_trend.png", dpi=150)
plt.close()

# ۴. نمودار ۳: سهم منابع درآمدی (مقایسه لگاریتمی برای دیده شدن هر سه منبع)
rev_sources = pd.Series({
    "Premium": users["prem_revenue"].sum(),
    "Traffic": users["traffic_revenue"].sum(),
    "Ads": users["ad_revenue"].sum(),
})

fig, ax = plt.subplots(figsize=(7, 4.5))
rev_sources.plot(kind="bar", ax=ax, color=["#2f855a", "#d69e2e", "#c53030"], log=True)
ax.set_title("Revenue Breakdown by Source (Log Scale - Rials)")
ax.set_ylabel("Revenue (Rials, log scale)")
ax.set_xticklabels(rev_sources.index, rotation=0)
for i, v in enumerate(rev_sources):
    ax.text(i, v * 1.15, f"{v/1e6:,.1f}M", ha="center", fontsize=9)
plt.tight_layout()
plt.savefig("charts/3_revenue_sources.png", dpi=150)
plt.close()

# ۵. نمودار ۴: هیت‌مپ همبستگی شاخص‌های رفتاری و درآمدی
fig, ax = plt.subplots(figsize=(8, 6.5))
im = ax.imshow(corr_spearman.values, cmap="coolwarm", vmin=-1, vmax=1)
ax.set_xticks(range(len(cols)))
ax.set_yticks(range(len(cols)))
ax.set_xticklabels(cols, rotation=45, ha="right")
ax.set_yticklabels(cols)
for i in range(len(cols)):
    for j in range(len(cols)):
        ax.text(j, i, f"{corr_spearman.values[i, j]:.2f}", ha="center", va="center", color="black", fontsize=8)
plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
ax.set_title("Spearman Correlation Matrix (User Behavior & Revenue)")
plt.tight_layout()
plt.savefig("charts/4_correlation_heatmap.png", dpi=150)
plt.close()

print("\nSaved 4 charts in ./charts/ folder successfully.")
