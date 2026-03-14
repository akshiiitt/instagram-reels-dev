#!/usr/bin/env python3
"""
Instagram Reels Auto-Uploader
Uses instagrapi (private mobile API) — no Meta/Facebook API needed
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

# ─────────────────────────────────────────────────────────────────────────────
# CONFIGURATION — EDIT ONLY THESE LINES
# ─────────────────────────────────────────────────────────────────────────────
USERNAME    = "viralltrolls"
PASSWORD    = "viraltrolls@123"
CAPTION     = """ 🇯🇵 Você pisaria no chão e ainda ajudaria a gerar energia?

Em pontos movimentados do Japão, foram instalados pisos inteligentes que convertem o impacto dos passos em eletricidade. Ao caminhar, a pressão exercida ativa um sistema interno capaz de transformar esse movimento em energia.

Em áreas como Shibuya, por onde circula um grande volume de pessoas todos os dias, a tecnologia já foi usada para alimentar iluminação em LED, painéis informativos e sensores.

Uma alternativa criativa que aproveita o fluxo urbano para contribuir com soluções mais sustentáveis nas grandes cidades.

#Japao #Tecnologia #Inovacao #Sustentabilidade #Curiosidade """

BASE_DIR = "/data/start/ig-automation"
TO_POST     = os.path.join(BASE_DIR, "to_post")
POSTED      = os.path.join(BASE_DIR, "posted")
LOGS        = os.path.join(BASE_DIR, "logs")
SESSION     = os.path.join(BASE_DIR, "session.json")
# ─────────────────────────────────────────────────────────────────────────────

def log(message):
    """Write log with timestamp"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_line = f"[{timestamp}] {message}"
    print(log_line)
    log_file = os.path.join(LOGS, "upload.log")
    with open(log_file, "a") as f:
        f.write(log_line + "\n")

def get_next_video():
    """Get the oldest .mp4 file from to_post folder"""
    files = sorted(glob.glob(os.path.join(TO_POST, "*.mp4")))
    if not files:
        log("NO FILES FOUND in to_post folder. All done or folder is empty.")
        print(json.dumps({"status": "no_files"}))
        sys.exit(0)
    log(f"Found {len(files)} video(s). Next: {os.path.basename(files[0])}")
    return files[0]

def reencode_video(input_path):
    """
    Re-encode video with ffmpeg:
    - Strips all metadata (prevents duplicate detection by Instagram)
    - Forces 9:16 aspect ratio (1080x1920) with black bars if needed
    - Ensures H.264 + AAC codec (Instagram requirement)
    """
    output_path = input_path.replace(".mp4", "_processed.mp4")
    
    cmd = [
        "ffmpeg", "-y",                          # overwrite output if exists
        "-i", input_path,                         # input file
        "-vf", "scale=1080:1920:force_original_aspect_ratio=decrease,"
               "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black",  # 9:16 with black bars
        "-c:v", "libx264",                        # H.264 video codec
        "-crf", "23",                             # quality (lower = better, 18-28 range)
        "-preset", "fast",                        # encoding speed
        "-c:a", "aac",                            # AAC audio codec
        "-b:a", "128k",                           # audio bitrate
        "-ar", "44100",                           # audio sample rate
        "-map_metadata", "-1",                    # STRIP ALL METADATA (important!)
        "-movflags", "+faststart",                # optimize for streaming
        output_path
    ]
    
    log(f"Re-encoding video: {os.path.basename(input_path)}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        log(f"FFmpeg error: {result.stderr}")
        raise RuntimeError(f"FFmpeg failed: {result.stderr}")
    
    log(f"Re-encoding complete: {os.path.basename(output_path)}")
    return output_path

def create_thumbnail(video_path):
    """Extract first frame as thumbnail"""
    thumb_path = video_path.replace(".mp4", "_thumb.jpg")
    cmd = [
        "ffmpeg", "-y",
        "-i", video_path,
        "-ss", "00:00:01",          # grab frame at 1 second
        "-vframes", "1",
        "-q:v", "2",                # high quality JPEG
        thumb_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode == 0:
        return thumb_path
    return None

def login_instagram():
    """
    Login with session persistence.
    NEVER call fresh login every time — Instagram detects login velocity.
    """
    from instagrapi import Client
    from instagrapi.exceptions import LoginRequired, BadPassword, TwoFactorRequired

    cl = Client()
    
    # Human-like random delays between API requests (3 to 9 seconds)
    cl.delay_range = [3, 9]
    
    if os.path.exists(SESSION):
        log("Loading existing session...")
        cl.load_settings(SESSION)
        try:
            cl.login(USERNAME, PASSWORD)
            # Test if session is actually valid
            cl.get_timeline_feed()
            log("Session valid. Logged in successfully.")
            return cl
        except LoginRequired:
            log("Session expired. Performing fresh login...")
        except Exception as e:
            log(f"Session test failed ({e}). Performing fresh login...")
    
    # Fresh login
    log("Performing fresh login...")
    try:
        cl.login(USERNAME, PASSWORD)
        cl.dump_settings(SESSION)
        log("Fresh login successful. Session saved.")
        return cl
    except BadPassword:
        log("ERROR: Wrong password. Check your credentials.")
        sys.exit(1)
    except TwoFactorRequired:
        log("ERROR: 2FA is enabled. Disable 2FA on your Instagram account first.")
        sys.exit(1)
    except Exception as e:
        log(f"Login failed: {e}")
        raise

def upload_reel(cl, video_path, caption):
    """Upload video as Instagram Reel"""
    
    thumb_path = create_thumbnail(video_path)
    
    log(f"Starting upload: {os.path.basename(video_path)}")
    log("This may take 1-3 minutes for large files...")
    
    kwargs = {
        "path": Path(video_path),
        "caption": caption,
    }
    
    if thumb_path and os.path.exists(thumb_path):
        kwargs["thumbnail"] = Path(thumb_path)
        log("Thumbnail attached.")
    
    # Upload as Reel (clip_upload = Instagram Reels)
    media = cl.clip_upload(**kwargs)
    
    # Clean up thumbnail
    if thumb_path and os.path.exists(thumb_path):
        os.remove(thumb_path)
    
    return media

def main():
    log("=" * 60)
    log("Instagram Reels Auto-Uploader Started")
    
    # Step 1: Get next video
    original_path = get_next_video()
    
    # Step 2: Re-encode video
    try:
        processed_path = reencode_video(original_path)
    except RuntimeError as e:
        log(f"Re-encoding failed: {e}")
        sys.exit(1)
    
    # Step 3: Login to Instagram
    try:
        cl = login_instagram()
    except Exception as e:
        log(f"Login failed: {e}")
        if os.path.exists(processed_path):
            os.remove(processed_path)
        sys.exit(1)
    
    # Step 4: Upload the Reel
    try:
        # Random human-like wait before uploading (5-15 seconds)
        wait_time = random.uniform(5, 15)
        log(f"Waiting {wait_time:.1f}s before upload (human simulation)...")
        time.sleep(wait_time)
        
        media = upload_reel(cl, processed_path, CAPTION)
        
        log(f"SUCCESS! Reel uploaded!")
        log(f"Reel URL: https://www.instagram.com/reels/{media.code}/")
        log(f"Media ID: {media.pk}")
        
        # Step 5: Archive the original video
        dest = os.path.join(POSTED, os.path.basename(original_path))
        shutil.move(original_path, dest)
        log(f"Video archived to: {dest}")
        
        # Step 6: Clean up processed file
        if os.path.exists(processed_path):
            os.remove(processed_path)
        
        # Output JSON for n8n to read
        result = {
            "status": "success",
            "reel_url": f"https://www.instagram.com/reels/{media.code}/",
            "media_id": str(media.pk),
            "filename": os.path.basename(original_path)
        }
        print(json.dumps(result))
        
    except Exception as e:
        log(f"Upload failed: {e}")
        # Clean up processed file on failure
        if os.path.exists(processed_path):
            os.remove(processed_path)
        print(json.dumps({"status": "error", "message": str(e)}))
        sys.exit(1)
    
    log("=" * 60)

if __name__ == "__main__":
    main()