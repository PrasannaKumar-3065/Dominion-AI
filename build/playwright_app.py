"""
PlaywrightApp - Main Application
=================================
Auto-detects first run, guides user through setup,
then provides a dashboard with Playwright browser automation.
"""

import sys
import json
import sqlite3
import hashlib
import os
from pathlib import Path
from datetime import datetime

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QStackedWidget, QMessageBox,
    QScrollArea, QFrame, QDialog, QDialogButtonBox, QTextEdit,
    QRadioButton, QGroupBox, QSizePolicy, QSpacerItem
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QPixmap, QFont, QColor, QPalette, QImage, QIcon

# ─────────────────────────────────────────────────────────────
#  PATHS  (works both as script and frozen .exe)
# ─────────────────────────────────────────────────────────────

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).parent
else:
    BASE_DIR = Path(__file__).parent

DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH  = DATA_DIR / "app_data.db"

# ─────────────────────────────────────────────────────────────
#  DATABASE
# ─────────────────────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT    UNIQUE NOT NULL,
                password TEXT    NOT NULL,
                email    TEXT    DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS forms (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id    INTEGER NOT NULL,
                title      TEXT    NOT NULL,
                fields     TEXT    NOT NULL,
                created_at TEXT    NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );
        """)

def hash_pw(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()

def has_any_user() -> bool:
    with get_db() as conn:
        row = conn.execute("SELECT COUNT(*) as c FROM users").fetchone()
        return row["c"] > 0

def has_any_form(user_id: int) -> bool:
    with get_db() as conn:
        row = conn.execute(
            "SELECT COUNT(*) as c FROM forms WHERE user_id=?", (user_id,)
        ).fetchone()
        return row["c"] > 0

# ─────────────────────────────────────────────────────────────
#  DESIGN TOKENS
# ─────────────────────────────────────────────────────────────

ACCENT   = "#4F46E5"
ACCENT_H = "#4338CA"
BG       = "#F1F5F9"
CARD_BG  = "#FFFFFF"
BORDER   = "#E2E8F0"
TEXT     = "#0F172A"
SUBTEXT  = "#64748B"
SUCCESS  = "#16A34A"
DANGER   = "#DC2626"

def styled_btn(text, primary=True, danger=False, small=False) -> QPushButton:
    btn = QPushButton(text)
    pad = "7px 14px" if small else "10px 22px"
    fs  = "13px"     if small else "14px"
    if danger:
        bg, hover, color = "#FEE2E2", "#FECACA", DANGER
        border = f"1.5px solid {DANGER}"
    elif primary:
        bg, hover, color, border = ACCENT, ACCENT_H, "white", "none"
    else:
        bg, hover, color, border = "white", "#F8FAFC", TEXT, f"1.5px solid {BORDER}"
    btn.setStyleSheet(f"""
        QPushButton {{
            background:{bg}; color:{color};
            border:{border}; border-radius:8px;
            padding:{pad}; font-size:{fs}; font-weight:600;
        }}
        QPushButton:hover   {{ background:{hover}; }}
        QPushButton:pressed {{ opacity:0.8; }}
        QPushButton:disabled{{ opacity:0.5; }}
    """)
    return btn

def input_field(placeholder="", password=False) -> QLineEdit:
    f = QLineEdit()
    f.setPlaceholderText(placeholder)
    if password:
        f.setEchoMode(QLineEdit.EchoMode.Password)
    f.setStyleSheet(f"""
        QLineEdit {{
            border:1.5px solid {BORDER}; border-radius:8px;
            padding:10px 14px; font-size:14px; background:white; color:{TEXT};
        }}
        QLineEdit:focus {{ border-color:{ACCENT}; }}
    """)
    f.setMinimumHeight(44)
    return f

def label(text, size=13, bold=False, color=None) -> QLabel:
    lbl = QLabel(text)
    lbl.setStyleSheet(
        f"font-size:{size}px;"
        f"{'font-weight:700;' if bold else ''}"
        f"color:{color or TEXT}; border:none;"
    )
    return lbl

def card(radius=14) -> QFrame:
    f = QFrame()
    f.setStyleSheet(f"""
        QFrame {{
            background:{CARD_BG};
            border:1.5px solid {BORDER};
            border-radius:{radius}px;
        }}
    """)
    return f

# ─────────────────────────────────────────────────────────────
#  PLAYWRIGHT WORKER
# ─────────────────────────────────────────────────────────────

class BrowserWorker(QThread):
    finished = pyqtSignal(bytes, str)
    error    = pyqtSignal(str)

    def __init__(self, headless=True, url="https://www.google.com", parent=None):
        super().__init__(parent)
        self.headless = headless
        self.url      = url

    def run(self):
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=self.headless)
                ctx     = browser.new_context(viewport={"width": 1280, "height": 800})
                page    = ctx.new_page()
                page.goto(self.url, wait_until="domcontentloaded", timeout=30_000)
                shot = page.screenshot(full_page=False)
                browser.close()
            self.finished.emit(shot, f"✅  Screenshot captured from {self.url}")
        except Exception as e:
            self.error.emit(str(e))

# ─────────────────────────────────────────────────────────────
#  FIRST-RUN WELCOME / SETUP PAGE
# ─────────────────────────────────────────────────────────────

class WelcomePage(QWidget):
    """Shown on very first launch — no users exist yet."""
    setup_done = pyqtSignal(int, str)   # user_id, username

    def __init__(self):
        super().__init__()
        self.setStyleSheet(f"background:{BG};")
        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        c = card()
        c.setFixedWidth(460)
        lay = QVBoxLayout(c)
        lay.setContentsMargins(40, 40, 40, 40)
        lay.setSpacing(16)

        lay.addWidget(label("👋  Welcome to PlaywrightApp", 22, bold=True))
        lay.addWidget(label(
            "No account found. Let's set up your profile to get started.",
            13, color=SUBTEXT
        ))

        sep = QFrame(); sep.setFixedHeight(1)
        sep.setStyleSheet(f"background:{BORDER}; border:none;")
        lay.addWidget(sep)

        lay.addWidget(label("Create Your Account", 15, bold=True))

        for attr, ph, pw in [
            ("u_in",  "Choose a username",  False),
            ("p_in",  "Choose a password",  True),
            ("e_in",  "Email (optional)",   False),
        ]:
            setattr(self, attr, input_field(ph, pw))
            lay.addWidget(getattr(self, attr))

        self.msg = label("", 12, color=DANGER)
        lay.addWidget(self.msg)

        btn = styled_btn("Create Account & Get Started")
        btn.setMinimumHeight(46)
        btn.clicked.connect(self._create)
        lay.addWidget(btn)

        outer.addWidget(c)

    def _create(self):
        u = self.u_in.text().strip()
        p = self.p_in.text()
        e = self.e_in.text().strip()
        if not u or not p:
            self.msg.setText("Username and password are required."); return
        if len(p) < 4:
            self.msg.setText("Password must be at least 4 characters."); return
        try:
            with get_db() as conn:
                conn.execute(
                    "INSERT INTO users(username,password,email) VALUES(?,?,?)",
                    (u, hash_pw(p), e)
                )
                uid = conn.execute("SELECT id FROM users WHERE username=?", (u,)).fetchone()["id"]
            self.setup_done.emit(uid, u)
        except sqlite3.IntegrityError:
            self.msg.setText("Username already taken.")

# ─────────────────────────────────────────────────────────────
#  LOGIN PAGE
# ─────────────────────────────────────────────────────────────

class LoginPage(QWidget):
    login_success = pyqtSignal(int, str)
    go_register   = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setStyleSheet(f"background:{BG};")
        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        c = card()
        c.setFixedWidth(420)
        lay = QVBoxLayout(c)
        lay.setContentsMargins(40, 40, 40, 40)
        lay.setSpacing(14)

        lay.addWidget(label("🌐  PlaywrightApp", 24, bold=True))
        lay.addWidget(label("Sign in to continue", 13, color=SUBTEXT))

        self.u_in = input_field("Username")
        self.p_in = input_field("Password", password=True)
        lay.addWidget(label("Username", 13, bold=True))
        lay.addWidget(self.u_in)
        lay.addWidget(label("Password", 13, bold=True))
        lay.addWidget(self.p_in)

        self.msg = label("", 12, color=DANGER)
        lay.addWidget(self.msg)

        login_btn = styled_btn("Login")
        login_btn.setMinimumHeight(46)
        login_btn.clicked.connect(self._login)
        self.p_in.returnPressed.connect(self._login)
        lay.addWidget(login_btn)

        reg_row = QHBoxLayout()
        reg_row.addWidget(label("Don't have an account?", 12, color=SUBTEXT))
        reg_btn = QPushButton("Register")
        reg_btn.setStyleSheet(f"border:none; color:{ACCENT}; font-size:12px; font-weight:600; background:transparent;")
        reg_btn.clicked.connect(self.go_register.emit)
        reg_row.addWidget(reg_btn)
        reg_row.addStretch()
        lay.addLayout(reg_row)

        outer.addWidget(c)

    def _login(self):
        u, p = self.u_in.text().strip(), self.p_in.text()
        if not u or not p:
            self.msg.setText("Both fields required."); return
        with get_db() as conn:
            row = conn.execute(
                "SELECT id FROM users WHERE username=? AND password=?", (u, hash_pw(p))
            ).fetchone()
        if row:
            self.login_success.emit(row["id"], u)
        else:
            self.msg.setText("Invalid username or password.")

# ─────────────────────────────────────────────────────────────
#  REGISTER PAGE
# ─────────────────────────────────────────────────────────────

class RegisterPage(QWidget):
    register_success = pyqtSignal(int, str)
    go_login         = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setStyleSheet(f"background:{BG};")
        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        c = card()
        c.setFixedWidth(420)
        lay = QVBoxLayout(c)
        lay.setContentsMargins(40, 40, 40, 40)
        lay.setSpacing(14)

        lay.addWidget(label("Create Account", 22, bold=True))
        self.u_in = input_field("Username")
        self.p_in = input_field("Password", password=True)
        self.e_in = input_field("Email (optional)")
        for lbl_text, widget in [("Username",self.u_in),("Password",self.p_in),("Email",self.e_in)]:
            lay.addWidget(label(lbl_text, 13, bold=True))
            lay.addWidget(widget)

        self.msg = label("", 12, color=DANGER)
        lay.addWidget(self.msg)

        btn = styled_btn("Register")
        btn.setMinimumHeight(46)
        btn.clicked.connect(self._register)
        lay.addWidget(btn)

        back_btn = QPushButton("← Back to Login")
        back_btn.setStyleSheet(f"border:none; color:{ACCENT}; font-size:12px; font-weight:600; background:transparent;")
        back_btn.clicked.connect(self.go_login.emit)
        lay.addWidget(back_btn)

        outer.addWidget(c)

    def _register(self):
        u = self.u_in.text().strip()
        p = self.p_in.text()
        e = self.e_in.text().strip()
        if not u or not p:
            self.msg.setText("Username and password required."); return
        try:
            with get_db() as conn:
                conn.execute("INSERT INTO users(username,password,email) VALUES(?,?,?)",
                             (u, hash_pw(p), e))
                uid = conn.execute("SELECT id FROM users WHERE username=?", (u,)).fetchone()["id"]
            self.register_success.emit(uid, u)
        except sqlite3.IntegrityError:
            self.msg.setText("Username already taken.")

# ─────────────────────────────────────────────────────────────
#  FIRST-FORM PROMPT  (user logged in but no forms yet)
# ─────────────────────────────────────────────────────────────

class FirstFormPage(QWidget):
    """Prompt user to create their first form."""
    create_form = pyqtSignal()
    skip        = pyqtSignal()

    def __init__(self, username=""):
        super().__init__()
        self.setStyleSheet(f"background:{BG};")
        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        c = card()
        c.setFixedWidth(480)
        lay = QVBoxLayout(c)
        lay.setContentsMargins(40, 40, 40, 40)
        lay.setSpacing(18)

        lay.addWidget(label(f"Hi {username}! 🎉", 22, bold=True))
        lay.addWidget(label(
            "You haven't created any forms yet.\n"
            "A form lets you save data associated with a browser task.\n"
            "Click below to create your first one!",
            13, color=SUBTEXT
        ))

        btn = styled_btn("＋  Create My First Form")
        btn.setMinimumHeight(46)
        btn.clicked.connect(self.create_form.emit)
        lay.addWidget(btn)

        skip_btn = styled_btn("Skip — Go to Dashboard", primary=False)
        skip_btn.clicked.connect(self.skip.emit)
        lay.addWidget(skip_btn)

        outer.addWidget(c)

# ─────────────────────────────────────────────────────────────
#  BROWSER MODE DIALOG
# ─────────────────────────────────────────────────────────────

class BrowserModeDialog(QDialog):
    def __init__(self, form_title, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Launch Browser")
        self.setMinimumWidth(400)
        self.setStyleSheet(f"background:{BG};")

        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 28, 28, 28)
        lay.setSpacing(16)

        lay.addWidget(label(f"Open browser for:", 13, color=SUBTEXT))
        lay.addWidget(label(f'"{form_title}"', 16, bold=True))

        grp = QGroupBox("Browser Mode")
        grp.setStyleSheet(f"""
            QGroupBox {{ font-weight:700; color:{TEXT};
                border:1.5px solid {BORDER}; border-radius:10px; padding:12px; }}
            QGroupBox::title {{ subcontrol-origin:margin; left:12px; }}
        """)
        g_lay = QVBoxLayout(grp)
        self.headless_rb = QRadioButton("🕶️  Headless  (background, faster)")
        self.headed_rb   = QRadioButton("🖥️  Headed   (visible browser window)")
        self.headless_rb.setChecked(True)
        for rb in (self.headless_rb, self.headed_rb):
            rb.setStyleSheet(f"font-size:13px; color:{TEXT};")
            g_lay.addWidget(rb)
        lay.addWidget(grp)

        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    @property
    def headless(self): return self.headless_rb.isChecked()

# ─────────────────────────────────────────────────────────────
#  FORM EDITOR DIALOG
# ─────────────────────────────────────────────────────────────

class FormDialog(QDialog):
    def __init__(self, form_data=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Form Editor")
        self.setMinimumWidth(500)
        self.setStyleSheet(f"background:{BG};")

        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 28, 28, 28)
        lay.setSpacing(14)

        lay.addWidget(label("Form Title", 13, bold=True))
        self.title_in = input_field("e.g. Contact Info")
        lay.addWidget(self.title_in)

        lay.addWidget(label('Fields  (JSON object — {"Key": "Value", ...})', 13, bold=True))
        self.fields_edit = QTextEdit()
        self.fields_edit.setStyleSheet(f"""
            QTextEdit {{
                border:1.5px solid {BORDER}; border-radius:8px;
                padding:10px; font-size:13px; font-family:monospace;
                background:white; color:{TEXT};
            }}
        """)
        self.fields_edit.setPlaceholderText('{\n  "Name": "Alice",\n  "Email": "alice@example.com"\n}')
        self.fields_edit.setMinimumHeight(160)
        lay.addWidget(self.fields_edit)

        if form_data:
            self.title_in.setText(form_data.get("title", ""))
            fields = form_data.get("fields", {})
            if isinstance(fields, str): fields = json.loads(fields)
            self.fields_edit.setPlainText(json.dumps(fields, indent=2))

        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        btns.accepted.connect(self._validate)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def _validate(self):
        title = self.title_in.text().strip()
        raw   = self.fields_edit.toPlainText().strip()
        if not title:
            QMessageBox.warning(self, "Validation", "Title is required."); return
        try:
            fields = json.loads(raw) if raw else {}
        except json.JSONDecodeError as e:
            QMessageBox.warning(self, "JSON Error", str(e)); return
        self._result = {"title": title, "fields": fields}
        self.accept()

    def get_result(self): return getattr(self, "_result", None)

# ─────────────────────────────────────────────────────────────
#  SCREENSHOT DIALOG
# ─────────────────────────────────────────────────────────────

class ScreenshotDialog(QDialog):
    def __init__(self, shot_bytes: bytes, status: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Browser Screenshot")
        self.setMinimumSize(900, 600)
        self.setStyleSheet(f"background:{BG};")

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 20, 20, 20)
        lay.setSpacing(12)

        status_lbl = label(status, 14, bold=True, color=SUCCESS)
        lay.addWidget(status_lbl)

        img_lbl = QLabel()
        img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        qimg = QImage.fromData(shot_bytes)
        pix  = QPixmap.fromImage(qimg).scaledToWidth(860, Qt.TransformationMode.SmoothTransformation)
        img_lbl.setPixmap(pix)

        scroll = QScrollArea()
        scroll.setWidget(img_lbl)
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(f"border:1.5px solid {BORDER}; border-radius:10px;")
        lay.addWidget(scroll)

        row = QHBoxLayout()
        save_btn  = styled_btn("💾  Save Screenshot", primary=False)
        close_btn = styled_btn("Close")
        save_btn.clicked.connect(lambda: self._save(shot_bytes))
        close_btn.clicked.connect(self.accept)
        row.addWidget(save_btn)
        row.addStretch()
        row.addWidget(close_btn)
        lay.addLayout(row)

    def _save(self, data: bytes):
        from PyQt6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getSaveFileName(self, "Save Screenshot", "screenshot.png", "PNG (*.png)")
        if path:
            with open(path, "wb") as f: f.write(data)
            QMessageBox.information(self, "Saved", f"Screenshot saved to:\n{path}")

# ─────────────────────────────────────────────────────────────
#  FORM CARD
# ─────────────────────────────────────────────────────────────

class FormCard(QFrame):
    open_browser = pyqtSignal(dict)
    edit_req     = pyqtSignal(dict)
    delete_req   = pyqtSignal(int)

    def __init__(self, form: dict):
        super().__init__()
        self.form = form
        self.setStyleSheet(f"""
            QFrame {{
                background:white; border:1.5px solid {BORDER}; border-radius:12px;
            }}
            QFrame:hover {{ border-color:{ACCENT}; }}
        """)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(8)

        top = QHBoxLayout()
        top.addWidget(label(form["title"], 15, bold=True))
        top.addStretch()
        top.addWidget(label(form["created_at"][:10], 11, color=SUBTEXT))
        lay.addLayout(top)

        fields = json.loads(form["fields"]) if isinstance(form["fields"], str) else form["fields"]
        preview = "  ·  ".join(f"{k}: {v}" for k, v in list(fields.items())[:4]) or "(no fields)"
        lay.addWidget(label(preview, 12, color=SUBTEXT))

        btns = QHBoxLayout()
        b_open   = styled_btn("🌐  Open Browser",    small=True)
        b_edit   = styled_btn("✏️  Edit",            primary=False, small=True)
        b_delete = styled_btn("🗑️  Delete",          danger=True,   small=True)
        for b in (b_open, b_edit, b_delete):
            b.setFixedHeight(32)
        btns.addWidget(b_open)
        btns.addWidget(b_edit)
        btns.addWidget(b_delete)
        btns.addStretch()
        lay.addLayout(btns)

        b_open.clicked.connect(lambda: self.open_browser.emit(dict(form)))
        b_edit.clicked.connect(lambda: self.edit_req.emit(dict(form)))
        b_delete.clicked.connect(lambda: self.delete_req.emit(form["id"]))

# ─────────────────────────────────────────────────────────────
#  DASHBOARD
# ─────────────────────────────────────────────────────────────

class DashboardPage(QWidget):
    logout_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.user_id  = None
        self.username = None
        self._worker  = None
        self._build()

    def _build(self):
        self.setStyleSheet(f"background:{BG};")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── navbar ──
        nav = QFrame()
        nav.setStyleSheet(f"background:{ACCENT}; border-radius:0px;")
        nav.setFixedHeight(58)
        nav_lay = QHBoxLayout(nav)
        nav_lay.setContentsMargins(28, 0, 28, 0)
        nav_lay.addWidget(label("🌐  PlaywrightApp", 18, bold=True, color="white"))
        nav_lay.addStretch()
        self.user_lbl = label("", 13, color="white")
        nav_lay.addWidget(self.user_lbl)
        logout_btn = QPushButton("Logout")
        logout_btn.setStyleSheet("""
            QPushButton { color:white; background:rgba(255,255,255,0.2);
                border:1px solid rgba(255,255,255,0.4); border-radius:7px;
                padding:6px 16px; font-size:13px; font-weight:600; }
            QPushButton:hover { background:rgba(255,255,255,0.3); }
        """)
        logout_btn.clicked.connect(self.logout_signal.emit)
        nav_lay.addWidget(logout_btn)
        root.addWidget(nav)

        # ── body ──
        body = QWidget()
        body_lay = QVBoxLayout(body)
        body_lay.setContentsMargins(32, 28, 32, 24)
        body_lay.setSpacing(18)

        hdr = QHBoxLayout()
        hdr.addWidget(label("Your Forms", 22, bold=True))
        hdr.addStretch()
        new_btn = styled_btn("＋  New Form")
        new_btn.clicked.connect(self._create_form)
        hdr.addWidget(new_btn)
        body_lay.addLayout(hdr)

        self.status_lbl = label("", 13, color=SUBTEXT)
        body_lay.addWidget(self.status_lbl)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("border:none;")
        self.cards_w   = QWidget()
        self.cards_lay = QVBoxLayout(self.cards_w)
        self.cards_lay.setSpacing(12)
        self.cards_lay.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(self.cards_w)
        body_lay.addWidget(scroll)

        root.addWidget(body)

    # ── public ──
    def load_user(self, user_id, username):
        self.user_id  = user_id
        self.username = username
        self.user_lbl.setText(f"👤  {username}")
        self._refresh()

    def open_new_form_dialog(self):
        """Called externally to trigger new-form creation."""
        self._create_form()

    def _refresh(self):
        while self.cards_lay.count():
            w = self.cards_lay.takeAt(0)
            if w.widget(): w.widget().deleteLater()

        with get_db() as conn:
            forms = conn.execute(
                "SELECT * FROM forms WHERE user_id=? ORDER BY id DESC", (self.user_id,)
            ).fetchall()

        if not forms:
            e = label("No forms yet — click ＋ New Form to create one.", 14, color=SUBTEXT)
            e.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.cards_lay.addWidget(e)
        else:
            for row in forms:
                fc = FormCard(dict(row))
                fc.open_browser.connect(self._launch_browser)
                fc.edit_req.connect(self._edit_form)
                fc.delete_req.connect(self._delete_form)
                self.cards_lay.addWidget(fc)

    # ── CRUD ──
    def _create_form(self):
        dlg = FormDialog(parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            d = dlg.get_result()
            with get_db() as conn:
                conn.execute(
                    "INSERT INTO forms(user_id,title,fields,created_at) VALUES(?,?,?,?)",
                    (self.user_id, d["title"], json.dumps(d["fields"]),
                     datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
                )
            self._refresh()

    def _edit_form(self, form):
        dlg = FormDialog(form_data=form, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            d = dlg.get_result()
            with get_db() as conn:
                conn.execute("UPDATE forms SET title=?,fields=? WHERE id=?",
                             (d["title"], json.dumps(d["fields"]), form["id"]))
            self._refresh()

    def _delete_form(self, fid):
        if QMessageBox.question(self, "Delete", "Delete this form?",
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                                ) == QMessageBox.StandardButton.Yes:
            with get_db() as conn:
                conn.execute("DELETE FROM forms WHERE id=?", (fid,))
            self._refresh()

    # ── browser ──
    def _launch_browser(self, form):
        dlg = BrowserModeDialog(form["title"], parent=self)
        if dlg.exec() != QDialog.DialogCode.Accepted: return

        self.status_lbl.setText("⏳  Launching browser…")
        self.status_lbl.setStyleSheet(f"font-size:13px;color:{ACCENT};")

        self._worker = BrowserWorker(headless=dlg.headless, parent=self)
        self._worker.finished.connect(self._on_done)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_done(self, shot, msg):
        self.status_lbl.setText(msg)
        self.status_lbl.setStyleSheet(f"font-size:13px;color:{SUCCESS};")
        ScreenshotDialog(shot, msg, parent=self).exec()

    def _on_error(self, err):
        self.status_lbl.setText(f"❌  {err}")
        self.status_lbl.setStyleSheet(f"font-size:13px;color:{DANGER};")
        QMessageBox.critical(self, "Browser Error", err)

# ─────────────────────────────────────────────────────────────
#  MAIN WINDOW  — orchestrates all pages
# ─────────────────────────────────────────────────────────────

class MainWindow(QMainWindow):
    # Page indices
    P_WELCOME    = 0
    P_LOGIN      = 1
    P_REGISTER   = 2
    P_FIRST_FORM = 3
    P_DASHBOARD  = 4

    def __init__(self):
        super().__init__()
        self.setWindowTitle("PlaywrightApp")
        self.resize(1000, 700)
        self.setMinimumSize(800, 560)

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.welcome_page   = WelcomePage()
        self.login_page     = LoginPage()
        self.register_page  = RegisterPage()
        self.first_form_page= FirstFormPage()
        self.dashboard      = DashboardPage()

        for p in (self.welcome_page, self.login_page, self.register_page,
                  self.first_form_page, self.dashboard):
            self.stack.addWidget(p)

        # signals
        self.welcome_page.setup_done.connect(self._after_login)
        self.login_page.login_success.connect(self._after_login)
        self.login_page.go_register.connect(lambda: self.stack.setCurrentIndex(self.P_REGISTER))
        self.register_page.register_success.connect(self._after_login)
        self.register_page.go_login.connect(lambda: self.stack.setCurrentIndex(self.P_LOGIN))
        self.first_form_page.create_form.connect(self._go_create_first)
        self.first_form_page.skip.connect(lambda: self.stack.setCurrentIndex(self.P_DASHBOARD))
        self.dashboard.logout_signal.connect(self._logout)

        # decide first screen
        if has_any_user():
            self.stack.setCurrentIndex(self.P_LOGIN)
        else:
            self.stack.setCurrentIndex(self.P_WELCOME)

    def _after_login(self, uid, username):
        self.dashboard.load_user(uid, username)
        if not has_any_form(uid):
            self.first_form_page.__init__(username)   # refresh name
            self.stack.setCurrentIndex(self.P_FIRST_FORM)
        else:
            self.stack.setCurrentIndex(self.P_DASHBOARD)

    def _go_create_first(self):
        self.stack.setCurrentIndex(self.P_DASHBOARD)
        self.dashboard.open_new_form_dialog()

    def _logout(self):
        self.stack.setCurrentIndex(self.P_LOGIN)

# ─────────────────────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    init_db()
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    win = MainWindow()
    win.show()
    sys.exit(app.exec())
