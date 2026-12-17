import json
from collections import Counter

type_counts = Counter()
detail_counts = Counter()
ad_events = Counter()
premium_plans = Counter()
bad_lines = 0
min_ts = None
max_ts = None

with open("events.jsonl", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            bad_lines += 1
            continue

        mtype = row.get("messageType")
        type_counts[mtype] += 1

        ts = row.get("eventTime")
        if isinstance(ts, (int, float)):
            min_ts = ts if min_ts is None or ts < min_ts else min_ts
            max_ts = ts if max_ts is None or ts > max_ts else max_ts

        if mtype == 1:
            detail_counts[(row.get("chatType"), row.get("messageTypeDetail"), row.get("mediaType"))] += 1
        elif mtype == 4:
            ad_events[row.get("event")] += 1
        elif mtype == 5:
            premium_plans[row.get("plan")] += 1

print("Bad JSON lines:", bad_lines)
print("Message types:", dict(type_counts))
print("Min / Max eventTime (ms):", min_ts, max_ts)
print("Msg breakdown (chatType, detail, mediaType):", dict(detail_counts))
print("Ad events:", dict(ad_events))
print("Premium plans:", dict(premium_plans))
