#!/usr/bin/env python3
# DIABLO GLORY WEB PANEL
import os, sys, json, time, threading, subprocess, signal
from pathlib import Path
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash

BASE = Path(__file__).resolve().parent
ACCOUNTS = BASE / "accounts.json"
LOG_PATH = BASE / "diablo_web.log"
MAIN = BASE / "main.py"
app = Flask(__name__)
app.secret_key = os.environ.get("DIABLO_SECRET_KEY", "change-this-diablo-secret-key")
ADMIN_USER = os.environ.get("DIABLO_ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("DIABLO_ADMIN_PASS", "diablo123")
PORT = int(os.environ.get("PORT", "20000"))
proc = None
proc_lock = threading.Lock()
log_lock = threading.Lock()
logs = []
MAX_LOGS = 1200

def add_log(line):
    line = str(line).rstrip()
    if not line: return
    with log_lock:
        logs.append({"time": time.strftime("%H:%M:%S"), "message": line[-2000:]})
        del logs[:-MAX_LOGS]
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception: pass

def read_accounts():
    try:
        data = json.loads(ACCOUNTS.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []

def save_accounts(data):
    ACCOUNTS.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

def reader(p):
    try:
        for line in iter(p.stdout.readline, ''):
            add_log(line)
    finally:
        p.stdout.close()

def is_running():
    return proc is not None and proc.poll() is None

def require_login(fn):
    @wraps(fn)
    def wrapped(*a, **k):
        if not session.get("logged_in"):
            if request.path.startswith("/api/"):
                return jsonify(ok=False, error="Login required"), 401
            return redirect(url_for("login"))
        return fn(*a, **k)
    return wrapped

@app.route("/", methods=["GET"])
def home():
    return redirect(url_for("dashboard" if session.get("logged_in") else "login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        user = request.form.get("username", "")
        password = request.form.get("password", "")
        if user == ADMIN_USER and password == ADMIN_PASS:
            session["logged_in"] = True
            return redirect(url_for("dashboard"))
        error = "Incorrect username or password"
    return render_template("login.html", error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
@require_login
def dashboard():
    return render_template("dashboard.html")

@app.route("/api/status")
@require_login
def api_status():
    return jsonify(ok=True, running=is_running(), pid=proc.pid if is_running() else None,
                   accounts=len(read_accounts()), logs=len(logs))

@app.route("/api/accounts")
@require_login
def api_accounts():
    # Never return passwords or tokens to the browser.
    safe = [{k:v for k,v in a.items() if k not in ("password","token","jwt_token")}
            for a in read_accounts() if isinstance(a, dict)]
    return jsonify(accounts=safe)

@app.route("/api/upload-accounts", methods=["POST"])
@require_login
def upload_accounts():
    f = request.files.get("file")
    if not f: return jsonify(ok=False, error="Choose a JSON file"), 400
    try:
        data = json.loads(f.read().decode("utf-8-sig"))
        if not isinstance(data, list): raise ValueError("JSON root must be a list")
        clean=[]
        for item in data:
            if not isinstance(item, dict): continue
            uid=str(item.get("uid","")).strip()
            password=str(item.get("password","")).strip()
            if uid and password:
                row=dict(item); row["uid"]=uid; row["password"]=password
                row.setdefault("region","BD")
                clean.append(row)
        if not clean: raise ValueError("No valid accounts. Each account needs uid and password.")
        save_accounts(clean)
        add_log(f"[DIABLO WEB] Uploaded {len(clean)} account(s)")
        return jsonify(ok=True, count=len(clean))
    except Exception as e:
        return jsonify(ok=False, error=str(e)), 400

@app.route("/api/add-account", methods=["POST"])
@require_login
def add_account():
    body=request.get_json(silent=True) or {}
    uid=str(body.get("uid","")).strip(); password=str(body.get("password","")).strip()
    if not uid or not password: return jsonify(ok=False,error="UID and password are required"),400
    data=read_accounts()
    if any(str(x.get("uid"))==uid for x in data):
        return jsonify(ok=False,error="UID already exists"),409
    data.append({"uid":uid,"password":password,"region":str(body.get("region") or "BD").upper(),
                 "clan_id":str(body.get("clan_id") or "").strip()})
    save_accounts(data); add_log(f"[DIABLO WEB] Account added: {uid}")
    return jsonify(ok=True)

@app.route("/api/delete-account", methods=["POST"])
@require_login
def delete_account():
    body=request.get_json(silent=True) or {}; uid=str(body.get("uid",""))
    data=read_accounts(); new=[x for x in data if str(x.get("uid"))!=uid]
    save_accounts(new)
    return jsonify(ok=True, deleted=len(data)-len(new))

@app.route("/api/start", methods=["POST"])
@require_login
def start_bot():
    global proc
    with proc_lock:
        if is_running(): return jsonify(ok=False,error="DIABLO is already running"),409
        if not MAIN.exists(): return jsonify(ok=False,error="main.py not found"),500
        add_log("[DIABLO WEB] Starting bot engine...")
        try:
            proc=subprocess.Popen([sys.executable, str(MAIN), "--autoload"], cwd=str(BASE),
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                encoding="utf-8", errors="replace", bufsize=1)
            threading.Thread(target=reader,args=(proc,),daemon=True).start()
            return jsonify(ok=True,pid=proc.pid)
        except Exception as e:
            add_log("[START ERROR] "+str(e)); return jsonify(ok=False,error=str(e)),500

@app.route("/api/stop", methods=["POST"])
@require_login
def stop_bot():
    global proc
    with proc_lock:
        if not is_running(): return jsonify(ok=False,error="Bot is not running"),400
        try:
            proc.terminate()
            add_log("[DIABLO WEB] Stop signal sent")
            return jsonify(ok=True)
        except Exception as e: return jsonify(ok=False,error=str(e)),500

@app.route("/api/logs")
@require_login
def api_logs():
    with log_lock: data=list(logs[-250:])
    return jsonify(logs=data)

@app.route("/api/clear-logs", methods=["POST"])
@require_login
def clear_logs():
    with log_lock: logs.clear()
    add_log("[DIABLO WEB] Console cleared")
    return jsonify(ok=True)

if __name__ == "__main__":
    print(f"DIABLO GLORY WEB PANEL → http://0.0.0.0:{PORT}")
    app.run(host="0.0.0.0", port=PORT, threaded=True)
