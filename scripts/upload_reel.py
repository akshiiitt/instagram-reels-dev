#!/usr/bin/env python3
"""
Instagram Reels Auto-Uploader
Uses instagrapi (private mobile API) — no Meta/Facebook API needed.
Credentials loaded from .env — never hardcoded.
"""

import sys
import os
import json
import glob
import shutil
import random
import time
import subprocess
from pathlib import Path
from datetime import datetime

# Load credentials from .env file
# from dotenv import load_dotenv

BASE_DIR = "/data/start/ig-automation"


# ─────────────────────────────────────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────────────────────────────────────
USERNAME = "viralltrolls"
PASSWORD = "viraltrolls@123"
CAPTION = """ 🇯🇵 Você pisaria no chão e ainda ajudaria a gerar energia?

Em pontos movimentados do Japão, foram instalados pisos inteligentes que convertem o impacto dos passos em eletricidade. Ao caminhar, a pressão exercida ativa um sistema interno capaz de transformar esse movimento em energia.

Em áreas como Shibuya, por onde circula um grande volume de pessoas todos os dias, a tecnologia já foi usada para alimentar iluminação em LED, painéis informativos e sensores.

Uma alternativa criativa que aproveita o fluxo urbano para contribuir com soluções mais sustentáveis nas grandes cidades.

#Japao #Tecnologia #Inovacao #Sustentabilidade #Curiosidade """

TO_POST  = os.path.join(BASE_DIR, "to_post")
POSTED   = os.path.join(BASE_DIR, "posted")
LOGS     = os.path.join(BASE_DIR, "logs")
SESSION  = os.path.join(BASE_DIR, "session.json")

# Modern device profile — Samsung Galaxy S24, Android 14
# Used only when a fresh login is needed (session expired/invalid).
# Current valid session is NOT disturbed.
MODERN_DEVICE = {
    "app_version":    "410.0.0.39.119",
    "android_version": 34,
    "android_release": "14",
    "dpi":             "420dpi",
    "resolution":      "1080x2340",
    "manufacturer":    "samsung",
    "device":          "SM-S921B",
    "model":           "SM-S921B",
    "cpu":             "arm64-v8a",
    "version_code":    "427313739",
}
MODERN_UA = (
    "Instagram {app_version} Android "
    "({android_version}/{android_release}; {dpi}; {resolution}; "
    "{manufacturer}; {model}; {device}; {cpu}; en_US; {version_code})"
).format(**MODERN_DEVICE)
# ─────────────────────────────────────────────────────────────────────────────


def log(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] {message}"
    print(line)
    with open(os.path.join(LOGS, "upload.log"), "a") as f:
        f.write(line + "\n")


def get_next_video():
    files = sorted(glob.glob(os.path.join(TO_POST, "*.mp4")))
    if not files:
        log("NO FILES FOUND in to_post folder.")
        print(json.dumps({"status": "no_files"}))
        sys.exit(0)
    log(f"Found {len(files)} video(s). Next: {os.path.basename(files[0])}")
    return files[0]


def reencode_video(input_path):
    output_path = input_path.replace(".mp4", "_processed.mp4")
    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-vf",
        "scale=1080:1920:force_original_aspect_ratio=decrease,"
        "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black",
        "-c:v", "libx264",
        "-crf", "23",
        "-preset", "fast",
        "-c:a", "aac",
        "-b:a", "128k",
        "-ar", "44100",
        "-map_metadata", "-1",   # strip ALL metadata
        "-movflags", "+faststart",
        output_path,
    ]
    log(f"Re-encoding: {os.path.basename(input_path)}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        log(f"FFmpeg error: {result.stderr[-300:]}")
        raise RuntimeError(f"FFmpeg failed")
    log(f"Re-encode complete: {os.path.basename(output_path)}")
    return output_path


def create_thumbnail(video_path):
    thumb = video_path.replace(".mp4", "_thumb.jpg")
    cmd = ["ffmpeg", "-y", "-i", video_path,
           "-ss", "00:00:01", "-vframes", "1", "-q:v", "2", thumb]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return thumb if result.returncode == 0 else None


def login_instagram():
    from instagrapi import Client
    from instagrapi.exceptions import LoginRequired, BadPassword, TwoFactorRequired

    if not USERNAME or not PASSWORD:
        log("ERROR: IG_USERNAME / IG_PASSWORD not set. Check your .env file.")
        sys.exit(1)

    cl = Client()
    cl.delay_range = [3, 9]

    # ── Try existing session first ──
    if os.path.exists(SESSION):
        log("Loading existing session...")
        cl.load_settings(SESSION)
        try:
            cl.login(USERNAME, PASSWORD)
            cl.get_timeline_feed()
            log("Session valid. Logged in successfully.")
            return cl
        except LoginRequired:
            log("Session expired — will fresh-login with modern device profile.")
        except Exception as e:
            log(f"Session check failed ({e}) — will fresh-login with modern device profile.")
        os.remove(SESSION)

    # ── Fresh login with modern Samsung S24 / Android 14 profile ──
    log("Setting device: Samsung S24 / Android 14 / Instagram 410.x")
    cl.set_settings({
        "device_settings": MODERN_DEVICE,
        "user_agent": MODERN_UA,
    })

    log("Performing fresh login...")
    try:
        cl.login(USERNAME, PASSWORD)
        cl.dump_settings(SESSION)
        log("Fresh login OK. Session saved with modern device profile.")
        return cl
    except BadPassword:
        log("ERROR: Wrong password. Check .env IG_PASSWORD.")
        sys.exit(1)
    except TwoFactorRequired:
        log("ERROR: 2FA is enabled. Disable 2FA on Instagram first.")
        sys.exit(1)
    except Exception as e:
        log(f"Login failed: {e}")
        raise


def upload_reel(cl, video_path, caption):
    thumb = create_thumbnail(video_path)
    log(f"Starting upload: {os.path.basename(video_path)}")
    log("(may take 1-3 min for large files...)")

    kwargs = {"path": Path(video_path), "caption": caption}
    if thumb and os.path.exists(thumb):
        kwargs["thumbnail"] = Path(thumb)
        log("Thumbnail attached.")

    media = cl.clip_upload(**kwargs)

    if thumb and os.path.exists(thumb):
        os.remove(thumb)
    return media


def main():
    log("=" * 60)
    log("Instagram Reels Auto-Uploader Started")

    original_path = get_next_video()

    try:
        processed_path = reencode_video(original_path)
    except RuntimeError:
        sys.exit(1)

    try:
        cl = login_instagram()
    except Exception as e:
        log(f"Login failed: {e}")
        if os.path.exists(processed_path):
            os.remove(processed_path)
        sys.exit(1)

    try:
        wait = random.uniform(8, 20)
        log(f"Human-like pause: {wait:.1f}s before upload...")
        time.sleep(wait)

        media = upload_reel(cl, processed_path, CAPTION)

        log(f"SUCCESS! Reel uploaded!")
        log(f"URL: https://www.instagram.com/reels/{media.code}/")
        log(f"Media ID: {media.pk}")

        dest = os.path.join(POSTED, os.path.basename(original_path))
        shutil.move(original_path, dest)
        log(f"Archived to: {dest}")

        if os.path.exists(processed_path):
            os.remove(processed_path)

        print(json.dumps({
            "status":    "success",
            "reel_url":  f"https://www.instagram.com/reels/{media.code}/",
            "media_id":  str(media.pk),
            "filename":  os.path.basename(original_path),
        }))

    except Exception as e:
        log(f"Upload failed: {e}")
        if os.path.exists(processed_path):
            os.remove(processed_path)
        print(json.dumps({"status": "error", "message": str(e)}))
        sys.exit(1)

    log("=" * 60)


if __name__ == "__main__":
    main()
