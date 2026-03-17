#!/usr/bin/env python3
"""
Daily Schedule Generator
Generates 12-15 random posting times between 10 AM and 8 PM,
with a minimum 25-minute gap between any two posts.
Times are snapped to 5-minute marks so n8n's 5-min checker catches them exactly.

Run automatically by n8n at 9:45 AM daily.
Can also be run manually: python3 scripts/generate_schedule.py
"""

import json
import os
import random
import sys
from datetime import datetime, timedelta

BASE_DIR = "/data/start/ig-automation"
SCHEDULE_FILE = os.path.join(BASE_DIR, "schedule.json")


def generate(
    num_posts: int = None,
    start_hour: int = 18,
    end_hour: int = 21,
    min_gap_minutes: int = 10,
):
    now = datetime.now()
    today = now.strftime("%Y-%m-%d")

    # Build the posting window starting point.
    # If called after 10 AM (e.g. first-time setup or manual run mid-day),
    # start from "now + 10 min" so first post isn't immediate.
    window_start = now.replace(hour=start_hour, minute=0, second=0, microsecond=0)
    if now > window_start:
        # Snap "now" forward to next 5-min mark, then add a 10-min buffer
        mins_past = now.minute % 5
        extra = (5 - mins_past) if mins_past else 0
        window_start = now.replace(second=0, microsecond=0) + timedelta(minutes=extra + 10)

    window_end = now.replace(hour=end_hour, minute=0, second=0, microsecond=0)

    if window_start >= window_end:
        result = {
            "status": "skipped",
            "reason": "posting window has passed",
            "date": today,
        }
        print(json.dumps(result))
        return result

    # All 5-minute slots within the window
    slots = []
    t = window_start
    while t < window_end:
        slots.append(t)
        t += timedelta(minutes=5)

    if not slots:
        result = {"status": "skipped", "reason": "no available slots", "date": today}
        print(json.dumps(result))
        return result

    # How many posts fit given min gap?
    available_minutes = (window_end - window_start).total_seconds() / 60
    max_possible = max(1, int(available_minutes / min_gap_minutes))

    if num_posts is None:
        num_posts = min(random.randint(12, 15), max_possible)

    # Randomly pick slots respecting minimum gap
    random.shuffle(slots)
    chosen = []
    for candidate in slots:
        if len(chosen) >= num_posts:
            break
        too_close = any(
            abs((candidate - existing).total_seconds()) < min_gap_minutes * 60
            for existing in chosen
        )
        if not too_close:
            chosen.append(candidate)

    chosen.sort()

    schedule = {
        "date": today,
        "target_posts": num_posts,
        "posting_times": [t.strftime("%H:%M") for t in chosen],
        "posted": [],           # filled in by should_post_now.py as slots are claimed
        "generated_at": datetime.now().isoformat(),
    }

    with open(SCHEDULE_FILE, "w") as f:
        json.dump(schedule, f, indent=2)

    result = {
        "status": "success",
        "date": today,
        "target_posts": num_posts,
        "slots_generated": len(chosen),
        "posting_times": schedule["posting_times"],
        "window": f"{chosen[0].strftime('%H:%M')} → {chosen[-1].strftime('%H:%M')}",
    }
    print(json.dumps(result, ensure_ascii=False))
    return result


if __name__ == "__main__":
    generate()
