# Copyright © 2026 Devin B. Royal. All Rights Reserved.
"""JAVA1KIND™ White-Label Micro-SaaS Collection — J1K-WMS-012"""
import os, sys, secrets, subprocess, signal
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from flask import (Flask, Blueprint, render_template, request,
                   redirect, url_for, flash, jsonify)
from flask_login import (LoginManager, UserMixin, login_required,
                         login_user, logout_user, current_user)
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect, generate_csrf
from werkzeug.security import generate_password_hash, check_password_hash

try:
    from micro_saas_collection import (WhiteLabelConfig, AppointmentBookingApp,
                                        UptimeMonitorApp, DocumentApprovalApp)
    _HAS_ENGINE = True
except Exception:
    _HAS_ENGINE = False

DATA_DIR = os.environ.get("DATA_DIR", str(Path.home() / ".java1kind" / "wms"))
Path(DATA_DIR).mkdir(parents=True, exist_ok=True)

# Map of all 10 micro-SaaS apps with their info
MICRO_APPS = [
    {"id": "MS01", "name": "Appointment Booking", "icon": "📅", "port": 5101,
     "dir": "MICRO-SAAS-APPLICATIONS/MS01-APPOINTMENT-BOOKING",
     "desc": "Full scheduling system with client management, service catalog, and availability tracking.",
     "category": "Service Business"},
    {"id": "MS02", "name": "Website Uptime Monitor", "icon": "📡", "port": 5102,
     "dir": "MICRO-SAAS-APPLICATIONS/MS02-WEBSITE-UPTIME-MONITORING",
     "desc": "Real HTTP checks, incident tracking, and uptime dashboards for multiple websites.",
     "category": "DevOps"},
    {"id": "MS03", "name": "Document Approval", "icon": "✍️", "port": 5103,
     "dir": "MICRO-SAAS-APPLICATIONS/MS03-DIGITAL-DOCUMENT-APPROVAL",
     "desc": "Document workflows with submit/approve/reject sequences and full audit trail.",
     "category": "Workflow"},
    {"id": "MS04", "name": "Client Portal", "icon": "🏠", "port": 5104,
     "dir": "MICRO-SAAS-APPLICATIONS/MS04-CLIENT-PORTAL",
     "desc": "Branded self-service portal for clients to view projects, invoices, and messages.",
     "category": "Client Relations"},
    {"id": "MS05", "name": "Subscription Tracker", "icon": "🔄", "port": 5105,
     "dir": "MICRO-SAAS-APPLICATIONS/MS05-SUBSCRIPTION-TRACKING",
     "desc": "Track all subscriptions, renewal dates, costs, and prevent forgotten renewals.",
     "category": "Finance"},
    {"id": "MS06", "name": "Inventory Manager", "icon": "📦", "port": 5106,
     "dir": "MICRO-SAAS-APPLICATIONS/MS06-INVENTORY-MANAGEMENT",
     "desc": "Stock levels, suppliers, stock movements, and CSV export for small businesses.",
     "category": "Operations"},
    {"id": "MS07", "name": "Customer Feedback", "icon": "💬", "port": 5107,
     "dir": "MICRO-SAAS-APPLICATIONS/MS07-CUSTOMER-FEEDBACK",
     "desc": "Survey creation, response collection, and sentiment analysis for product teams.",
     "category": "Product"},
    {"id": "MS08", "name": "Compliance Reminders", "icon": "⏰", "port": 5108,
     "dir": "MICRO-SAAS-APPLICATIONS/MS08-COMPLIANCE-REMINDER",
     "desc": "Track regulatory deadlines, certification renewals, and compliance obligations.",
     "category": "Compliance"},
    {"id": "MS09", "name": "Expense Tracker", "icon": "💰", "port": 5109,
     "dir": "MICRO-SAAS-APPLICATIONS/MS09-BUSINESS-EXPENSE-TRACKING",
     "desc": "Record expenses, track budgets, categorize by project, and export for tax filing.",
     "category": "Finance"},
    {"id": "MS10", "name": "License Manager", "icon": "🔑", "port": 5110,
     "dir": "MICRO-SAAS-APPLICATIONS/MS10-DIGITAL-LICENSE-MANAGEMENT",
     "desc": "Generate, distribute, and validate software license keys with seat management.",
     "category": "Software"},
]

# Sibling micro-SaaS apps may sit beside this project (portfolio layout) or
# under MICRO_APPS_ROOT; the bundled apps/ dirs are placeholders only.
def _micro_root():
    env=os.environ.get("MICRO_APPS_ROOT")
    if env: return Path(env)
    here=Path(__file__).resolve().parent.parent
    for cand in (here.parent, here):
        if (cand/"MICRO-SAAS-APPLICATIONS").is_dir() or (cand/"MS01-APPOINTMENT-BOOKING").is_dir():
            return cand
    return here.parent
_PROC_MAP = {}  # app_id -> subprocess.Popen

app = Flask(__name__, template_folder="templates")
app.config.update(SECRET_KEY=os.environ.get("SECRET_KEY", secrets.token_hex(32)),
    SQLALCHEMY_DATABASE_URI=f"sqlite:///{DATA_DIR}/app.db",
    SQLALCHEMY_TRACK_MODIFICATIONS=False, WTF_CSRF_TIME_LIMIT=None)
db = SQLAlchemy(app); csrf = CSRFProtect(app)
login_manager = LoginManager(app); login_manager.login_view = "auth.login"

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(200), unique=True, nullable=False)
    password_hash = db.Column(db.String(500), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    def set_password(self, p): self.password_hash = generate_password_hash(p)
    def check_password(self, p): return check_password_hash(self.password_hash, p)

class MicroAppConfig(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    app_id = db.Column(db.String(10), unique=True, nullable=False)
    brand_name = db.Column(db.String(200), default="")
    brand_color = db.Column(db.String(10), default="#60a5fa")
    custom_domain = db.Column(db.String(300), default="")
    is_enabled = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

@login_manager.user_loader
def load_user(uid): return db.session.get(User, int(uid))

auth = Blueprint("auth", __name__)

@auth.route("/setup", methods=["GET","POST"])
def setup():
    if User.query.first(): return redirect(url_for("auth.login"))
    if request.method == "POST":
        if len(request.form.get("password","")) < 8 or not request.form.get("email"):
            flash("Email and a password of at least 8 characters are required.", "error"); return render_template("setup.html")
        u = User(name=request.form.get("name",""), email=request.form["email"])
        u.set_password(request.form["password"])
        db.session.add(u); db.session.commit(); login_user(u)
        flash("Account created!", "success"); return redirect(url_for("main.dashboard"))
    return render_template("setup.html")

@auth.route("/login", methods=["GET","POST"])
def login():
    if current_user.is_authenticated: return redirect(url_for("main.dashboard"))
    if not User.query.first(): return redirect(url_for("auth.setup"))
    if request.method == "POST":
        u = User.query.filter_by(email=request.form["email"]).first()
        if u and u.check_password(request.form["password"]):
            login_user(u); nxt=request.args.get("next") or ""; return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else url_for("main.dashboard"))
        flash("Invalid credentials.", "error")
    return render_template("login.html")

@auth.route("/logout")
@login_required
def logout(): logout_user(); return redirect(url_for("auth.login"))

main = Blueprint("main", __name__)

def _check_port(port):
    import socket
    with socket.socket() as s:
        try: s.bind(("127.0.0.1", port)); return False
        except OSError: return True

def _get_app_status():
    statuses = {}
    for ma in MICRO_APPS:
        pid_file = Path.home() / ".java1kind" / f"J1K-MS-{ma['id'][2:]}0{ma['id'][2:]}" / "app.pid"
        statuses[ma["id"]] = {
            "running": _check_port(ma["port"]),
            "port": ma["port"],
            "url": f"http://127.0.0.1:{ma['port']}"
        }
    return statuses

@main.route("/")
@login_required
def dashboard():
    statuses = _get_app_status()
    running = sum(1 for s in statuses.values() if s["running"])
    configs = {c.app_id: c for c in MicroAppConfig.query.all()}
    return render_template("dashboard.html", apps=MICRO_APPS, statuses=statuses,
                           running=running, configs=configs, engine_active=_HAS_ENGINE)

@main.route("/apps/<app_id>")
@login_required
def app_detail(app_id):
    ma = next((a for a in MICRO_APPS if a["id"] == app_id), None)
    if not ma: return redirect(url_for("main.dashboard"))
    config = MicroAppConfig.query.filter_by(app_id=app_id).first()
    status = _get_app_status().get(app_id, {})
    return render_template("app_detail.html", app=ma, config=config, status=status)

@main.route("/apps/<app_id>/configure", methods=["POST"])
@login_required
def configure_app(app_id):
    if app_id not in {a["id"] for a in MICRO_APPS}: return redirect(url_for("main.dashboard"))
    config = MicroAppConfig.query.filter_by(app_id=app_id).first()
    if not config:
        config = MicroAppConfig(app_id=app_id)
        db.session.add(config)
    config.brand_name = request.form.get("brand_name", "")
    import re as _re; _c=request.form.get("brand_color","#c9a227"); config.brand_color=_c if _re.fullmatch(r"#[0-9a-fA-F]{6}",_c) else "#c9a227"
    config.custom_domain = request.form.get("custom_domain","").strip().lower().removeprefix("https://").removeprefix("http://").split("/")[0][:300]
    db.session.commit()
    flash(f"Configuration saved for {app_id}.", "success")
    return redirect(url_for("main.app_detail", app_id=app_id))

@main.route("/api/launch/<app_id>", methods=["POST"])
@login_required
def api_launch(app_id):
    ma = next((a for a in MICRO_APPS if a["id"] == app_id), None)
    if not ma: return jsonify({"ok": False, "error": "App not found"}), 404
    if _check_port(ma["port"]):
        return jsonify({"ok": False, "error": "Already running"}), 409
    root=_micro_root()
    app_dir = root / ma["dir"]
    if not (app_dir/"src"/"app.py").exists():
        alt = root / Path(ma["dir"]).name
        if (alt/"src"/"app.py").exists(): app_dir = alt
    app_py = app_dir / "src" / "app.py"
    venv_py = app_dir / ".venv" / "bin" / "python"
    py = str(venv_py) if venv_py.exists() else sys.executable
    if not app_py.exists():
        return jsonify({"ok": False, "error": "Standalone app not found beside this collection; set MICRO_APPS_ROOT to the folder containing the micro-SaaS apps."}), 500
    try:
        log_path = Path.home() / ".java1kind" / app_id / "app.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        env = os.environ.copy(); env["FLASK_PORT"] = str(ma["port"])
        with open(log_path, "a") as lf:
            proc = subprocess.Popen([py, str(app_py)], cwd=str(app_dir), env=env,
                                     stdout=lf, stderr=lf, close_fds=True)
        _PROC_MAP[app_id] = proc
        return jsonify({"ok": True, "pid": proc.pid, "port": ma["port"]})
    except Exception as ex:
        return jsonify({"ok": False, "error": str(ex)}), 500

@main.route("/api/stop/<app_id>", methods=["POST"])
@login_required
def api_stop(app_id):
    proc = _PROC_MAP.pop(app_id, None)
    if proc:
        try: proc.terminate(); proc.wait(timeout=5)
        except: pass
    return jsonify({"ok": True})

@main.route("/api/status")
@login_required
def api_status():
    return jsonify(_get_app_status())

@main.route("/api/stats")
@login_required
def api_stats():
    statuses = _get_app_status()
    return jsonify({"total": len(MICRO_APPS),
                    "running": sum(1 for s in statuses.values() if s["running"]),
                    "engine_active": _HAS_ENGINE})

app.register_blueprint(auth); app.register_blueprint(main)

@app.after_request
def inject_csrf_cookie(response):
    try: response.set_cookie("csrf_token", generate_csrf(), httponly=False, samesite="Lax")
    except: pass
    return response

@app.before_request
def first_run_check():
    from flask import request as req
    allowed = ["auth.setup","auth.login","static"]
    if req.endpoint and not any(req.endpoint.startswith(e) for e in allowed):
        if not User.query.first(): return redirect(url_for("auth.setup"))

with app.app_context(): db.create_all()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", os.environ.get("FLASK_PORT", 5012)))
    print(f"JAVA1KIND™ White-Label Micro-SaaS Collection — http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port)
# Copyright © 2026 Devin B. Royal. All Rights Reserved.
