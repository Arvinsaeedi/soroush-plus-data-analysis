import numpy as np
import pandas as pd

df = pd.read_csv("cleaned_events.csv", low_memory=False)
df["event_dt"] = pd.to_datetime(df["eventTime"], unit="ms", utc=True)
df["event_date"] = df["event_dt"].dt.date
df["event_month"] = df["event_dt"].dt.to_period("M").astype(str)

# استخراج شناسه کاربران درگیر در هر نوع رویداد
actor_series = pd.Series(index=df.index, dtype="float64")
m1 = df["messageType"] == 1
m2 = df["messageType"] == 2
m3 = df["messageType"] == 3
m4 = df["messageType"] == 4
m5 = df["messageType"] == 5

actor_series.loc[m1] = df.loc[m1, "senderUserId"]
actor_series.loc[m2 | m4 | m5] = df.loc[m2 | m4 | m5, "userId"]
actor_series.loc[m3] = df.loc[m3, "callerUserId"]
df["actor_user_id"] = actor_series

# ۱. شاخص‌های کاربران فعال (DAU / MAU / Stickiness)
dau = df.groupby("event_date")["actor_user_id"].nunique()
mau = df.groupby("event_month")["actor_user_id"].nunique()
avg_dau = dau.mean()
avg_mau = mau.mean()
stickiness = (avg_dau / avg_mau) if avg_mau else 0.0

# ۲. شاخص‌های پیام‌رسانی و مدیا
msg_df = df[m1]
total_msgs = len(msg_df)
active_msg_senders = msg_df["senderUserId"].nunique()
msgs_per_sender = (total_msgs / active_msg_senders) if active_msg_senders else 0.0

media_msgs = msg_df[msg_df["clean_content_type"] != "text"]
dl_df = df[m2]
total_dls = len(dl_df)
dl_per_media_msg = (total_dls / len(media_msgs)) if len(media_msgs) else 0.0
total_dl_gb = dl_df["bytes"].sum() / (1024 ** 3)

# ۳. شاخص‌های تماس
call_df = df[m3]
total_calls = len(call_df)
video_call_share = (call_df["video"] == 1).mean() if total_calls else 0.0
avg_call_sec = call_df["durationSec"].mean() if total_calls else 0.0
avg_voice_sec = call_df.loc[call_df["video"] == 0, "durationSec"].mean()
avg_video_sec = call_df.loc[call_df["video"] == 1, "durationSec"].mean()

# ۴. شاخص‌های تبلیغات (CTR)
ad_df = df[m4]
ad_views = (ad_df["event"] == "view").sum()
ad_clicks = (ad_df["event"] == "click").sum()
ctr = (ad_clicks / ad_views) if ad_views else 0.0

# ۵. شاخص‌های پریمیوم
prem_df = df[m5]
total_prem_tx = len(prem_df)
paying_users = prem_df["userId"].nunique()
all_users = df["actor_user_id"].dropna().nunique()
prem_conv_rate = (paying_users / all_users) if all_users else 0.0
direct_prem_revenue = prem_df["amount"].sum()

print("=== KPI SUMMARY ===")
print(f"Average DAU: {avg_dau:,.2f}")
print(f"Average MAU: {avg_mau:,.2f}")
print(f"Stickiness (Avg DAU/MAU): {stickiness:.2%}")
print(f"Total Messages: {total_msgs:,} | Avg Msgs/Sender: {msgs_per_sender:.2f}")
print(f"Media Messages: {len(media_msgs):,} | Media Downloads: {total_dls:,} | Downloads/Media Msg: {dl_per_media_msg:.2f}")
print(f"Total Downloaded Traffic: {total_dl_gb:,.2f} GB")
print(f"Total Calls: {total_calls:,} | Video Share: {video_call_share:.2%}")
print(f"Avg Call Duration (sec): {avg_call_sec:.1f} (Voice: {avg_voice_sec:.1f}, Video: {avg_video_sec:.1f})")
print(f"Ad Views: {ad_views:,} | Ad Clicks: {ad_clicks:,} | CTR: {ctr:.2%}")
print(f"Premium Transactions: {total_prem_tx:,} | Paying Users: {paying_users:,} ({prem_conv_rate:.2%} of actors)")
print(f"Direct Premium Revenue (Rial): {direct_prem_revenue:,.0f}")

print("\n=== MESSAGES BY CHAT TYPE ===")
print(msg_df["chatType"].value_counts(normalize=True).mul(100).round(2))

print("\n=== PREMIUM REVENUE BY PLAN ===")
print(prem_df.groupby("plan")["amount"].agg(["count", "sum", "mean"]))
