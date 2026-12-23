import os
import secrets
from functools import wraps
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import requests

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET", secrets.token_hex(32))

DISCORD_API = "https://discord.com/api/v10"
BOT_TOKEN = os.environ.get("DISCORD_BOT_TOKEN", "")
# Set this to the server ID you administer.
ALLOWED_GUILD_ID = os.environ.get("ALLOWED_GUILD_ID", "")

def bot_headers():
    if not BOT_TOKEN:
        raise RuntimeError("DISCORD_BOT_TOKEN is not configured.")
    return {"Authorization": f"Bot {BOT_TOKEN}", "Content-Type": "application/json"}

def require_login(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("authorized"):
            return jsonify({"error": "سجّل دخول الإدارة أولاً."}), 401
        return fn(*args, **kwargs)
    return wrapper

@app.get("/")
def home():
    return render_template("index.html")

@app.post("/api/access")
def access():
    # A deliberate local admin gate; never put the bot token in browser code.
    key = request.json.get("key", "")
    expected = os.environ.get("DASHBOARD_PASSWORD", "")
    if not expected or not secrets.compare_digest(key, expected):
        return jsonify({"error": "رمز الدخول غير صحيح أو غير مضبوط في الاستضافة."}), 403
    session["authorized"] = True
    return jsonify({"ok": True})

@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify({"ok": True})

@app.get("/api/channels")
@require_login
def channels():
    if not ALLOWED_GUILD_ID:
        return jsonify({"error": "اضبط ALLOWED_GUILD_ID في إعدادات الاستضافة."}), 400
    r = requests.get(f"{DISCORD_API}/guilds/{ALLOWED_GUILD_ID}/channels", headers=bot_headers(), timeout=20)
    if not r.ok:
        return jsonify({"error": "تعذّر جلب الرومات. تأكد من إضافة تطبيق البوت للسيرفر وصلاحياته."}), r.status_code
    data = [c for c in r.json() if c.get("type") in (0, 5)]
    return jsonify([{"id": c["id"], "name": c["name"], "type": c["type"]} for c in data])

@app.post("/api/rename")
@require_login
def rename():
    body = request.json or {}
    channel_id = str(body.get("channel_id", ""))
    new_name = str(body.get("name", "")).strip()
    if not channel_id or not new_name or len(new_name) > 100:
        return jsonify({"error": "اختر روم واكتب اسماً من 1 إلى 100 حرف."}), 400
    # Only allow channels belonging to the configured guild.
    check = requests.get(f"{DISCORD_API}/guilds/{ALLOWED_GUILD_ID}/channels", headers=bot_headers(), timeout=20)
    if not check.ok or channel_id not in {str(c["id"]) for c in check.json()}:
        return jsonify({"error": "الروم غير موجود في السيرفر المحدد."}), 403
    r = requests.patch(f"{DISCORD_API}/channels/{channel_id}", headers=bot_headers(), json={"name": new_name}, timeout=20)
    if not r.ok:
        return jsonify({"error": "فشل تغيير الاسم. تحقق من صلاحية Manage Channels."}), r.status_code
    return jsonify({"ok": True, "name": r.json().get("name", new_name)})

@app.post("/api/announce")
@require_login
def announce():
    body = request.json or {}
    channel_id = str(body.get("channel_id", ""))
    message = str(body.get("message", "")).strip()
    if not channel_id or not message or len(message) > 2000:
        return jsonify({"error": "اختر روم واكتب رسالة (حتى 2000 حرف)."}), 400
    check = requests.get(f"{DISCORD_API}/guilds/{ALLOWED_GUILD_ID}/channels", headers=bot_headers(), timeout=20)
    if not check.ok or channel_id not in {str(c["id"]) for c in check.json()}:
        return jsonify({"error": "الروم غير موجود في السيرفر المحدد."}), 403
    r = requests.post(f"{DISCORD_API}/channels/{channel_id}/messages", headers=bot_headers(), json={"content": message, "allowed_mentions": {"parse": []}}, timeout=20)
    if not r.ok:
        return jsonify({"error": "فشل إرسال الرسالة. تحقق من صلاحية Send Messages."}), r.status_code
    return jsonify({"ok": True})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
