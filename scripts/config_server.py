# scripts/config_server.py
from flask import Flask, request, jsonify
from pathlib import Path
import os

app = Flask(__name__, static_folder="../dashboard", static_url_path="")
ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = ROOT / ".env"

@app.route("/api/config", methods=["GET"])
def get_config():
    config = {}
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                key, _, value = line.partition("=")
                config[key.strip()] = value.strip()
    return jsonify(config)

@app.route("/api/config", methods=["POST"])
def save_config():
    data = request.json
    lines = []
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text().splitlines():
            key = line.split("=")[0].strip()
            if key not in data:
                lines.append(line)
    for key, value in data.items():
        lines.append(f"{key}={value}")
    ENV_PATH.write_text("\n".join(lines) + "\n")
    return jsonify({"ok": True})

if __name__ == "__main__":
    app.run(port=8080)