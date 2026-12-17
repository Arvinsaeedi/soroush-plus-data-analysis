import json
from collections import Counter

users = set()
msg_ids = set()
media_dl_msg_ids = set()
orphan_media_dl = 0
neg_or_zero_duration = 0
neg_or_zero_bytes = 0
neg_or_zero_media_size = 0
neg_or_zero_amount = 0
media_size_mismatch = 0
msg_media_sizes = {}

with open("events.jsonl", "r", encoding="utf-8") as f:
    for line in f:
        r = json.loads(line)
        t = r.get("messageType")

        for k in ("senderUserId", "userId", "callerUserId", "calleeUserId"):
            if r.get(k) is not None:
                users.add(r[k])
        if r.get("chatType") == "private" and r.get("receiverId") is not None:
            users.add(r["receiverId"])

        if t == 1:
            mid = r.get("messageId")
            msg_ids.add(mid)
            ms = r.get("mediaSize", 0) or 0
            if ms < 0:
                neg_or_zero_media_size += 1
            if r.get("messageTypeDetail") == "media":
                msg_media_sizes[mid] = ms
        elif t == 2:
            mid = r.get("messageId")
            b = r.get("bytes", 0) or 0
            if b <= 0:
                neg_or_zero_bytes += 1
            media_dl_msg_ids.add(mid)
            if mid not in msg_media_sizes:
                orphan_media_dl += 1
            elif msg_media_sizes[mid] != b:
                media_size_mismatch += 1
        elif t == 3:
            if (r.get("durationSec") or 0) <= 0:
                neg_or_zero_duration += 1
        elif t == 5:
            if (r.get("amount") or 0) <= 0:
                neg_or_zero_amount += 1

print("Unique users (approx):", len(users))
print("Unique messageIds in msgType 1:", len(msg_ids))
print("Unique messageIds in msgType 2:", len(media_dl_msg_ids))
print("Media downloads without matching media msgId:", orphan_media_dl)
print("Media downloads with bytes != mediaSize:", media_size_mismatch)
print("Calls with durationSec <= 0:", neg_or_zero_duration)
print("Downloads with bytes <= 0:", neg_or_zero_bytes)
print("Media msgs with mediaSize < 0:", neg_or_zero_media_size)
print("Premium with amount <= 0:", neg_or_zero_amount)
