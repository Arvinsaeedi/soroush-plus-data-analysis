import json
import numpy as np
import pandas as pd

rows = []
seen_raw = set()
duplicates = 0

with open("events.jsonl", "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        if line in seen_raw:
            duplicates += 1
            continue
        seen_raw.add(line)
        rows.append(json.loads(line))

df = pd.DataFrame(rows)

# تبدیل زمان و استخراج تاریخ
df["event_dt"] = pd.to_datetime(df["eventTime"], unit="ms", utc=True)
df["event_date"] = df["event_dt"].dt.date

# استانداردسازی نوع محتوای پیام به‌صورت برداری
is_msg = df["messageType"] == 1
detail = df["messageTypeDetail"]
media_t = df["mediaType"].fillna("unknown_media")

df["clean_content_type"] = np.where(
    ~is_msg,
    None,
    np.where(detail == "text", "text", np.where(detail == "media", media_t, detail.fillna("unknown"))),
)

# شناسایی دانلودهای مدیا بدون پیام متناظر در همین فایل
media_msg_ids = set(
    df.loc[is_msg & (detail == "media"), "messageId"].dropna()
)
is_dl = df["messageType"] == 2
df["has_matched_media_msg"] = is_dl & df["messageId"].isin(media_msg_ids)

# تفکیک گیرنده چت شخصی از مقصد گروه/کانال
is_private_msg = is_msg & (df["chatType"] == "private")
is_group_or_channel_msg = is_msg & df["chatType"].isin(["group", "channel"])

df["target_user_id"] = df["receiverId"].where(is_private_msg, None)
df["target_chat_id"] = df["receiverId"].where(is_group_or_channel_msg, None)

print("Exact duplicate lines removed:", duplicates)
print("Date range (UTC):", df["event_dt"].min(), "to", df["event_dt"].max())
print("\nClean content types (messageType=1):")
print(df.loc[is_msg, "clean_content_type"].value_counts(dropna=False))

dl_df = df[is_dl]
print("\nMedia downloads matched vs unmatched:", dl_df["has_matched_media_msg"].value_counts().to_dict())

# ذخیره خروجی پاکسازی‌شده (اگر pyarrow نصب نبود، به جای آن از to_csv استفاده کن)
try:
    df.to_parquet("cleaned_events.parquet", index=False)
    print("\nSaved cleaned_events.parquet successfully.")
except Exception as e:
    print("\nParquet skipped (" + str(e) + "), saving cleaned_events.csv instead...")
    df.to_csv("cleaned_events.csv", index=False)
    print("Saved cleaned_events.csv successfully.")
