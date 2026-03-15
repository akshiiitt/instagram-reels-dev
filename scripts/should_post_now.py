#!/usr/bin/env python3
"""
Post-Time Checker — called by n8n every 5 minutes.

Logic:
  1. If outside 10 AM–8 PM window → skip
  2. If no schedule for today → auto-generate one, then continue
  3. Snap current time to nearest 5-min mark
  4. If that slot is in the schedule AND not yet claimed → claim it + return should_post=true
  5. Otherwise → return should_post=false

Claiming a slot immediately (before the upload starts) prevents double-posting
even if n8n fires twice in the same 5-min window.
"""

import json
import os
import subprocess
import sys
from datetime import datetime

BASE_DIR = "/data/start/ig-automation"
SCHEDULE_FILE = os.path.join(BASE_DIR, "schedule.json")
TO_POST_DIR = os.path.join(BASE_DIR, "to_post")


def _slot_for(dt: datetime) -> str:
    """Return 'HH:MM' snapped to the nearest lower 5-minute mark."""
    snapped = (dt.minute // 5) * 5
    return f"{dt.hour:02d}:{snapped:02d}"


def _videos_available() -> bool:
    try:
        return any(f.endswith(".mp4") for f in os.listdir(TO_POST_DIR))
    except FileNotFoundError:
        return False


def _load_or_generate_schedule(today: str) -> dict:
    """Load schedule.json. If missing or stale, generate a fresh one."""
    if os.path.exists(SCHEDULE_FILE):
        with open(SCHEDULE_FILE) as f:
            schedule = json.load(f)
        if schedule.get("date") == today:
            return schedule

    # Generate a fresh schedule (handles mid-day start gracefully)
    subprocess.run(
        ["python3", os.path.join(BASE_DIR, "scripts/generate_schedule.py")],
        capture_output=True,
    )

    if os.path.exists(SCHEDULE_FILE):
        with open(SCHEDULE_FILE) as f:
            return json.load(f)

    return {"date": today, "posting_times": [], "posted": []}


def check() -> dict:
    now = datetime.now()
    today = now.strftime("%Y-%m-%d")

    # 1. Window check (10:00–20:00)
    if now.hour < 10 or now.hour >= 20:
        return {
            "should_post": False,
            "reason": "outside_window",
            "time": now.strftime("%H:%M"),
        }

    # 2. Videos available?
    if not _videos_available():
        return {"should_post": False, "reason": "no_videos_in_to_post_folder"}

    # 3. Load / generate schedule
    schedule = _load_or_generate_schedule(today)

    # 4. Current 5-min slot
    slot = _slot_for(now)
    posting_times = schedule.get("posting_times", [])
    already_claimed = schedule.get("posted", [])
    remaining = [t for t in posting_times if t not in already_claimed]

    if slot not in posting_times:
        return {
            "should_post": False,
            "reason": "not_a_scheduled_slot",
            "current_slot": slot,
            "next_slots": remaining[:3],
        }

    if slot in already_claimed:
        return {
            "should_post": False,
            "reason": "slot_already_claimed",
            "slot": slot,
        }

    # 5. Claim the slot immediately to prevent double-trigger
    schedule["posted"].append(slot)
    with open(SCHEDULE_FILE, "w") as f:
        json.dump(schedule, f, indent=2)

    return {
        "should_post": True,
        "slot": slot,
        "remaining_today": len(remaining) - 1,  # minus the one we just claimed
    }


if __name__ == "__main__":
    result = check()
    print(json.dumps(result))
