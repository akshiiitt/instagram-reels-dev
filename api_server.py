#!/usr/bin/env python3
"""
Simple Flask API for n8n to trigger Instagram automation scripts.
Run this server and n8n will call it via HTTP Request nodes.
"""

from flask import Flask, jsonify
import subprocess
import os

app = Flask(__name__)
BASE_DIR = "/data/start/ig-automation"

@app.route('/generate-schedule', methods=['GET', 'POST'])
def generate_schedule():
    try:
        result = subprocess.run(
            [f"{BASE_DIR}/.venv/bin/python", f"{BASE_DIR}/scripts/generate_schedule.py"],
            capture_output=True,
            text=True,
            cwd=BASE_DIR
        )
        return jsonify({
            "stdout": result.stdout,
            "stderr": result.stderr,
            "exitCode": result.returncode
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/should-post-now', methods=['GET', 'POST'])
def should_post_now():
    try:
        result = subprocess.run(
            [f"{BASE_DIR}/.venv/bin/python", f"{BASE_DIR}/scripts/should_post_now.py"],
            capture_output=True,
            text=True,
            cwd=BASE_DIR
        )
        return jsonify({
            "stdout": result.stdout,
            "stderr": result.stderr,
            "exitCode": result.returncode
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/upload-reel', methods=['GET', 'POST'])
def upload_reel():
    try:
        result = subprocess.run(
            [f"{BASE_DIR}/.venv/bin/python", f"{BASE_DIR}/scripts/upload_reel.py"],
            capture_output=True,
            text=True,
            cwd=BASE_DIR
        )
        return jsonify({
            "stdout": result.stdout,
            "stderr": result.stderr,
            "exitCode": result.returncode
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "ok"})

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5555, debug=False)
