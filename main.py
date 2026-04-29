import sys
import sqlite3
import os
import hashlib
import hmac
import shutil
import json
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics import renderPDF
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib
matplotlib.use('QtAgg')

from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QLineEdit, QComboBox, QTableWidget, QTableWidgetItem,
    QMessageBox, QTabWidget, QScrollArea, QGridLayout, QFrame,
    QFileDialog, QSizePolicy, QSpacerItem, QHeaderView, QStatusBar,
    QGraphicsDropShadowEffect, QStackedWidget, QTextEdit
)
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, QRect, pyqtSignal
from PyQt6.QtGui import (
    QColor, QPalette, QFont, QLinearGradient, QPainter, QBrush,
    QPen, QIcon, QPixmap, QFontDatabase
)

DB_NAME = "classroom.db"

PALETTE = {
    "bg_deep":     "#0d0d14",
    "bg_panel":    "#13131f",
    "bg_card":     "#1a1a2e",
    "bg_input":    "#1e1e32",
    "accent":      "#6c63ff",
    "accent2":     "#00d4aa",
    "accent3":     "#ff6584",
    "text":        "#e8e8f0",
    "text_muted":  "#7878a0",
    "border":      "#2a2a45",
    "green":       "#1db954",
    "yellow":      "#f59e0b",
    "red":         "#ef4444",
    "purple":      "#8b5cf6",
}

GLOBAL_STYLE = f"""
QWidget {{
    background-color: {PALETTE['bg_deep']};
    color: {PALETTE['text']};
    font-family: 'Segoe UI', 'SF Pro Display', sans-serif;
    font-size: 13px;
}}

QTabWidget::pane {{
    border: 1px solid {PALETTE['border']};
    background-color: {PALETTE['bg_panel']};
    border-radius: 8px;
}}

QTabBar::tab {{
    background-color: {PALETTE['bg_card']};
    color: {PALETTE['text_muted']};
    padding: 10px 20px;
    border: 1px solid {PALETTE['border']};
    border-bottom: none;
    border-radius: 6px 6px 0 0;
    margin-right: 2px;
    font-weight: 600;
    font-size: 12px;
    letter-spacing: 0.5px;
}}

QTabBar::tab:selected {{
    background-color: {PALETTE['accent']};
    color: white;
    border-color: {PALETTE['accent']};
}}

QTabBar::tab:hover:!selected {{
    background-color: {PALETTE['bg_input']};
    color: {PALETTE['text']};
}}

QPushButton {{
    background-color: {PALETTE['accent']};
    color: white;
    padding: 9px 18px;
    border-radius: 7px;
    font-weight: 700;
    font-size: 12px;
    border: none;
    letter-spacing: 0.3px;
}}

QPushButton:hover {{
    background-color: #7d75ff;
}}

QPushButton:pressed {{
    background-color: #5a52e0;
}}

QPushButton#danger {{
    background-color: {PALETTE['red']};
}}

QPushButton#danger:hover {{
    background-color: #dc2626;
}}

QPushButton#secondary {{
    background-color: {PALETTE['bg_input']};
    color: {PALETTE['text']};
    border: 1px solid {PALETTE['border']};
}}

QPushButton#secondary:hover {{
    background-color: {PALETTE['bg_card']};
    border-color: {PALETTE['accent']};
}}

QPushButton#success {{
    background-color: {PALETTE['green']};
}}

QPushButton#success:hover {{
    background-color: #17a245;
}}

QLineEdit, QComboBox {{
    padding: 9px 13px;
    background-color: {PALETTE['bg_input']};
    color: {PALETTE['text']};
    border: 1px solid {PALETTE['border']};
    border-radius: 7px;
    font-size: 13px;
}}

QLineEdit:focus, QComboBox:focus {{
    border-color: {PALETTE['accent']};
    background-color: #1e1e38;
}}

QComboBox::drop-down {{
    border: none;
    padding-right: 8px;
}}

QComboBox QAbstractItemView {{
    background-color: {PALETTE['bg_card']};
    border: 1px solid {PALETTE['border']};
    selection-background-color: {PALETTE['accent']};
    color: {PALETTE['text']};
    padding: 4px;
}}

QTableWidget {{
    background-color: {PALETTE['bg_panel']};
    color: {PALETTE['text']};
    gridline-color: {PALETTE['border']};
    border: 1px solid {PALETTE['border']};
    border-radius: 8px;
    alternate-background-color: {PALETTE['bg_card']};
}}

QTableWidget::item {{
    padding: 8px 12px;
    border-bottom: 1px solid {PALETTE['border']};
}}

QTableWidget::item:selected {{
    background-color: rgba(108, 99, 255, 0.3);
    color: white;
}}

QHeaderView::section {{
    background-color: {PALETTE['bg_card']};
    color: {PALETTE['text_muted']};
    padding: 10px 14px;
    border: none;
    border-bottom: 2px solid {PALETTE['accent']};
    font-weight: 700;
    font-size: 11px;
    letter-spacing: 1px;
    text-transform: uppercase;
}}

QScrollArea {{
    border: none;
    background-color: transparent;
}}

QScrollBar:vertical {{
    background-color: {PALETTE['bg_card']};
    width: 8px;
    border-radius: 4px;
}}

QScrollBar::handle:vertical {{
    background-color: {PALETTE['border']};
    border-radius: 4px;
    min-height: 20px;
}}

QScrollBar::handle:vertical:hover {{
    background-color: {PALETTE['accent']};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}

QTextEdit {{
    background-color: {PALETTE['bg_input']};
    color: {PALETTE['text']};
    border: 1px solid {PALETTE['border']};
    border-radius: 7px;
    padding: 8px;
    font-family: 'Consolas', monospace;
    font-size: 12px;
}}

QMessageBox {{
    background-color: {PALETTE['bg_card']};
}}

QFrame#card {{
    background-color: {PALETTE['bg_card']};
    border: 1px solid {PALETTE['border']};
    border-radius: 12px;
}}
"""

def make_btn(text, style="primary", min_width=None):
    btn = QPushButton(text)
    if style == "danger":
        btn.setObjectName("danger")
    elif style == "secondary":
        btn.setObjectName("secondary")
    elif style == "success":
        btn.setObjectName("success")
    if min_width:
        btn.setMinimumWidth(min_width)
    return btn


def section_label(text):
    lbl = QLabel(text)
    lbl.setStyleSheet(f"""
        font-size: 11px;
        font-weight: 700;
        color: {PALETTE['text_muted']};
        letter-spacing: 1.5px;
        text-transform: uppercase;
        padding: 2px 0;
    """)
    return lbl


def stat_card(title, value, color=None):
    frame = QFrame()
    frame.setObjectName("card")
    frame.setMinimumHeight(90)
    frame.setStyleSheet(f"""
        QFrame#card {{
            background-color: {PALETTE['bg_card']};
            border: 1px solid {PALETTE['border']};
            border-radius: 12px;
            border-left: 4px solid {color or PALETTE['accent']};
        }}
    """)
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(16, 12, 16, 12)
    layout.setSpacing(4)

    t = QLabel(title)
    t.setStyleSheet(f"color: {PALETTE['text_muted']}; font-size: 11px; font-weight: 600; letter-spacing: 1px;")
    v = QLabel(str(value))
    v.setStyleSheet(f"color: {color or PALETTE['text']}; font-size: 24px; font-weight: 800;")

    layout.addWidget(t)
    layout.addWidget(v)
    return frame, v


def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT,
                role TEXT,
                action TEXT NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('admin', 'viewer'))
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS rooms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                capacity INTEGER NOT NULL CHECK(capacity > 0),
                type TEXT NOT NULL CHECK(type IN ('Normal', 'Lab'))
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS classes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject TEXT NOT NULL,
                students INTEGER NOT NULL CHECK(students > 0),
                required_type TEXT NOT NULL CHECK(required_type IN ('Normal', 'Lab')),
                timeslot TEXT NOT NULL
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS schedule (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject TEXT NOT NULL,
                room TEXT NOT NULL,
                timeslot TEXT NOT NULL,
                students INTEGER NOT NULL,
                capacity INTEGER NOT NULL,
                wasted_seats INTEGER NOT NULL
            )
        """)


class LoginWindow(QWidget):
    login_success = pyqtSignal(str, str)

    def __init__(self, connect_db, hash_fn, verify_fn, valid_text_fn):
        super().__init__()
        self.connect_db = connect_db
        self.hash_fn = hash_fn
        self.verify_fn = verify_fn
        self.valid_text_fn = valid_text_fn
        self.setWindowTitle("Smart Classroom System — Login")
        self.setFixedSize(440, 520)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(48, 40, 48, 40)
        layout.setSpacing(0)

        # Logo / icon area
        icon_lbl = QLabel("🏫")
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet("font-size: 52px; margin-bottom: 8px;")
        layout.addWidget(icon_lbl)

        title = QLabel("Smart Classroom")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(f"""
            font-size: 26px;
            font-weight: 800;
            color: {PALETTE['text']};
            letter-spacing: -0.5px;
        """)

        subtitle = QLabel("Allocation & Management System")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet(f"font-size: 13px; color: {PALETTE['text_muted']}; margin-bottom: 30px;")

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(24)

        # Username
        u_lbl = section_label("USERNAME")
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Enter your username")
        self.username_input.setMinimumHeight(42)

        # Password
        p_lbl = section_label("PASSWORD")
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Enter your password")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setMinimumHeight(42)
        self.password_input.returnPressed.connect(self.try_login)

        layout.addWidget(u_lbl)
        layout.addSpacing(6)
        layout.addWidget(self.username_input)
        layout.addSpacing(16)
        layout.addWidget(p_lbl)
        layout.addSpacing(6)
        layout.addWidget(self.password_input)
        layout.addSpacing(24)

        self.login_btn = make_btn("Sign In", min_width=120)
        self.login_btn.setMinimumHeight(44)
        self.login_btn.clicked.connect(self.try_login)

        self.setup_btn = make_btn("Create First Admin", "secondary", min_width=120)
        self.setup_btn.setMinimumHeight(44)
        self.setup_btn.clicked.connect(self.create_admin)

        layout.addWidget(self.login_btn)
        layout.addSpacing(10)
        layout.addWidget(self.setup_btn)

        self.status_lbl = QLabel("")
        self.status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_lbl.setStyleSheet(f"color: {PALETTE['red']}; font-size: 12px; margin-top: 10px;")
        layout.addSpacing(12)
        layout.addWidget(self.status_lbl)
        layout.addStretch()

        self._refresh_buttons()

    def _refresh_buttons(self):
        exists = self._user_exists()
        self.login_btn.setVisible(exists)
        self.setup_btn.setVisible(not exists)

    def _user_exists(self):
        with self.connect_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM users")
            return cur.fetchone()[0] > 0

    def try_login(self):
        username = self.username_input.text().strip()
        password = self.password_input.text()
        with self.connect_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT password_hash, salt, role FROM users WHERE username = ?", (username,))
            user = cur.fetchone()
        if not user or not self.verify_fn(password, user[0], user[1]):
            self.status_lbl.setText("✗  Invalid username or password")
            return
        self.login_success.emit(username, user[2])
        self.close()

    def create_admin(self):
        username = self.username_input.text().strip()
        password = self.password_input.text()
        if not self.valid_text_fn(username):
            self.status_lbl.setText("✗  Username must be 1–50 characters")
            return
        if len(password) < 8:
            self.status_lbl.setText("✗  Password must be at least 8 characters")
            return
        ph, salt = self.hash_fn(password)
        try:
            with self.connect_db() as conn:
                cur = conn.cursor()
                cur.execute("INSERT INTO users (username, password_hash, salt, role) VALUES (?, ?, ?, ?)",
                            (username, ph, salt, "admin"))
            self.status_lbl.setStyleSheet(f"color: {PALETTE['green']}; font-size: 12px;")
            self.status_lbl.setText("✓  Admin created! Please sign in.")
            self._refresh_buttons()
        except sqlite3.IntegrityError:
            self.status_lbl.setText("✗  Username already exists")


class SmartClassroomApp(QWidget):
    def __init__(self):
        super().__init__()
        self.current_user = None
        self.current_role = None
        self.simulation_steps = []
        self.current_step = 0

        self.setWindowTitle("Smart Classroom Allocation Visualizer")
        self.setMinimumSize(1200, 780)
        self.setGeometry(60, 40, 1300, 820)

        init_db()

        self._build_main_ui()
        self._show_login()

    # ─── DB ───────────────────────────────────────────────
    def connect_db(self):
        return sqlite3.connect(DB_NAME)

    def hash_password(self, password, salt=None):
        if salt is None:
            salt = os.urandom(16)
        ph = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100000)
        return ph.hex(), salt.hex()

    def verify_password(self, password, stored_hash, stored_salt):
        salt = bytes.fromhex(stored_salt)
        new_hash, _ = self.hash_password(password, salt)
        return hmac.compare_digest(new_hash, stored_hash)

    def valid_text(self, value):
        return value.strip() and len(value.strip()) <= 50

    def get_timeslots(self):
        return [
            "Mon 9-10", "Mon 10-11", "Mon 11-12",
            "Tue 9-10", "Tue 10-11", "Tue 11-12",
            "Wed 9-10", "Wed 10-11", "Wed 11-12",
            "Thu 9-10", "Thu 10-11", "Thu 11-12",
            "Fri 9-10", "Fri 10-11", "Fri 11-12"
        ]

    def log_action(self, action):
        u = self.current_user or "unknown"
        r = self.current_role or "unknown"
        with self.connect_db() as conn:
            conn.execute("INSERT INTO audit_logs (username, role, action) VALUES (?, ?, ?)", (u, r, action))

    # ─── LOGIN ─────────────────────────────────────────────
    def _show_login(self):
        self.hide()
        self.login_win = LoginWindow(self.connect_db, self.hash_password, self.verify_password, self.valid_text)
        self.login_win.login_success.connect(self._on_login)
        self.login_win.show()

    def _on_login(self, username, role):
        self.current_user = username
        self.current_role = role
        self.user_label.setText(f"  👤  {username}")
        self.role_badge.setText(role.upper())
        self.role_badge.setStyleSheet(f"""
            background-color: {'#6c63ff' if role == 'admin' else '#00d4aa'};
            color: white; font-size: 10px; font-weight: 700;
            padding: 3px 9px; border-radius: 10px;
        """)
        self._apply_role_restrictions()
        self.log_action("User logged in")
        self._load_all()
        self.show()

    def _apply_role_restrictions(self):
        is_admin = self.current_role == "admin"
        for widget in self.admin_only_widgets:
            widget.setEnabled(is_admin)
            widget.setToolTip("" if is_admin else "Admin access required")

    def logout_user(self):
        self.log_action("User logged out")
        self.current_user = None
        self.current_role = None
        self.hide()
        self._show_login()

    # ─── MAIN UI ───────────────────────────────────────────
    def _build_main_ui(self):
        self.admin_only_widgets = []
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Top Bar ──
        topbar = QFrame()
        topbar.setStyleSheet(f"""
            background-color: {PALETTE['bg_panel']};
            border-bottom: 1px solid {PALETTE['border']};
        """)
        topbar.setFixedHeight(56)
        tb_layout = QHBoxLayout(topbar)
        tb_layout.setContentsMargins(20, 0, 20, 0)

        logo_lbl = QLabel("🏫  Smart Classroom")
        logo_lbl.setStyleSheet("font-size: 16px; font-weight: 800; letter-spacing: -0.3px;")

        self.user_label = QLabel("  👤")
        self.user_label.setStyleSheet(f"color: {PALETTE['text_muted']}; font-size: 13px;")

        self.role_badge = QLabel("")
        self.role_badge.setStyleSheet(f"background-color: {PALETTE['accent']}; color: white; font-size: 10px; font-weight: 700; padding: 3px 9px; border-radius: 10px;")

        logout_btn = make_btn("Sign Out", "secondary")
        logout_btn.setFixedWidth(90)
        logout_btn.clicked.connect(self.logout_user)

        tb_layout.addWidget(logo_lbl)
        tb_layout.addStretch()
        tb_layout.addWidget(self.user_label)
        tb_layout.addSpacing(8)
        tb_layout.addWidget(self.role_badge)
        tb_layout.addSpacing(16)
        tb_layout.addWidget(logout_btn)

        root.addWidget(topbar)

        # ── Tabs ──
        content = QWidget()
        content.setStyleSheet(f"background-color: {PALETTE['bg_deep']};")
        c_layout = QVBoxLayout(content)
        c_layout.setContentsMargins(20, 16, 20, 16)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(False)
        self.tabs.addTab(self._build_dashboard_tab(), "📊  Dashboard")
        self.tabs.addTab(self._build_rooms_tab(),     "🚪  Rooms")
        self.tabs.addTab(self._build_classes_tab(),   "📚  Classes")
        self.tabs.addTab(self._build_schedule_tab(),  "🤖  AI Allocation")
        self.tabs.addTab(self._build_search_tab(),    "🔍  Search")
        self.tabs.addTab(self._build_conflict_tab(),  "⚠️  Conflicts")
        self.tabs.addTab(self._build_visual_tab(),    "🗺️  Live Map")
        self.tabs.addTab(self._build_users_tab(),     "👥  Users")
        self.tabs.addTab(self._build_backup_tab(),    "💾  Backup")
        self.tabs.addTab(self._build_audit_tab(),     "🔒  Security Logs")

        c_layout.addWidget(self.tabs)
        root.addWidget(content)

        # ── Status Bar ──
        self.status_bar = QStatusBar()
        self.status_bar.setStyleSheet(f"""
            QStatusBar {{
                background-color: {PALETTE['bg_panel']};
                color: {PALETTE['text_muted']};
                border-top: 1px solid {PALETTE['border']};
                font-size: 11px;
                padding: 0 12px;
            }}
        """)
        self.status_bar.showMessage("Ready")
        root.addWidget(self.status_bar)

    def _load_all(self):
        self.load_dashboard()
        self.load_rooms()
        self.load_classes()
        self.load_schedule()
        self.load_audit_logs()
        self.load_visual_map()

    def _set_status(self, msg):
        self.status_bar.showMessage(f"  {msg}   —   {datetime.now().strftime('%H:%M:%S')}")

    # ─── DASHBOARD ─────────────────────────────────────────
    def _build_dashboard_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(16)
        layout.setContentsMargins(8, 8, 8, 8)

        lbl = QLabel("System Overview")
        lbl.setStyleSheet("font-size: 20px; font-weight: 800; letter-spacing: -0.3px;")
        layout.addWidget(lbl)

        # Stat cards row
        self.stat_cards_layout = QHBoxLayout()
        self.stat_cards_layout.setSpacing(12)

        def make_stat(title, val, color):
            f, v = stat_card(title, val, color)
            f.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            return f, v

        self.sc_rooms_f, self.sc_rooms = make_stat("TOTAL ROOMS", "—", PALETTE['accent'])
        self.sc_classes_f, self.sc_classes = make_stat("TOTAL CLASSES", "—", PALETTE['accent2'])
        self.sc_alloc_f, self.sc_alloc = make_stat("ALLOCATED", "—", PALETTE['green'])
        self.sc_unalloc_f, self.sc_unalloc = make_stat("UNALLOCATED", "—", PALETTE['red'])
        self.sc_util_f, self.sc_util = make_stat("UTILIZATION", "—", PALETTE['yellow'])

        for f in [self.sc_rooms_f, self.sc_classes_f, self.sc_alloc_f, self.sc_unalloc_f, self.sc_util_f]:
            self.stat_cards_layout.addWidget(f)

        layout.addLayout(self.stat_cards_layout)

        # Chart area
        chart_frame = QFrame()
        chart_frame.setObjectName("card")
        chart_layout = QVBoxLayout(chart_frame)
        lbl2 = QLabel("Room Utilization")
        lbl2.setStyleSheet(f"font-size: 14px; font-weight: 700; color: {PALETTE['text_muted']};")
        chart_layout.addWidget(lbl2)

        self.figure = Figure(figsize=(8, 3.5), facecolor=PALETTE['bg_card'])
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setStyleSheet("background-color: transparent;")
        chart_layout.addWidget(self.canvas)

        refresh_btn = make_btn("↻  Refresh Dashboard", "secondary")
        refresh_btn.setFixedWidth(180)
        refresh_btn.clicked.connect(self.load_dashboard)
        chart_layout.addWidget(refresh_btn)

        layout.addWidget(chart_frame)
        return page

    def load_dashboard(self):
        with self.connect_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM rooms"); tr = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM classes"); tc = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM schedule"); ac = cur.fetchone()[0]
            cur.execute("SELECT SUM(students), SUM(capacity) FROM schedule"); res = cur.fetchone()
            cur.execute("SELECT room, SUM(students), SUM(capacity) FROM schedule GROUP BY room"); room_rows = cur.fetchall()

        used = res[0] or 0
        cap = res[1] or 0
        util = (used / cap * 100) if cap else 0
        unalloc = tc - ac

        self.sc_rooms.setText(str(tr))
        self.sc_classes.setText(str(tc))
        self.sc_alloc.setText(str(ac))
        self.sc_unalloc.setText(str(unalloc))
        self.sc_util.setText(f"{util:.1f}%")

        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.set_facecolor(PALETTE['bg_card'])
        self.figure.patch.set_facecolor(PALETTE['bg_card'])

        names = [r[0] for r in room_rows if r[2] and r[2] > 0]
        vals  = [(r[1]/r[2]*100) for r in room_rows if r[2] and r[2] > 0]

        if names:
            bar_colors = [PALETTE['green'] if v >= 80 else PALETTE['yellow'] if v >= 50 else PALETTE['red'] for v in vals]
            bars = ax.bar(names, vals, color=bar_colors, edgecolor='none', width=0.5)
            ax.set_ylim(0, 105)
            ax.set_ylabel("Utilization %", color=PALETTE['text_muted'], fontsize=10)
            ax.tick_params(colors=PALETTE['text_muted'], labelsize=9)
            ax.spines['bottom'].set_color(PALETTE['border'])
            ax.spines['left'].set_color(PALETTE['border'])
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
            for bar, val in zip(bars, vals):
                ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1,
                        f'{val:.0f}%', ha='center', va='bottom', color=PALETTE['text_muted'], fontsize=8)
        else:
            ax.text(0.5, 0.5, "No allocation data yet", ha='center', va='center',
                    color=PALETTE['text_muted'], fontsize=13)
            ax.set_axis_off()

        self.canvas.draw()

    # ─── ROOMS ─────────────────────────────────────────────
    def _build_rooms_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)

        lbl = QLabel("Manage Rooms")
        lbl.setStyleSheet("font-size: 20px; font-weight: 800;")
        layout.addWidget(lbl)

        form_frame = QFrame(); form_frame.setObjectName("card")
        form_layout = QVBoxLayout(form_frame)
        form_layout.addWidget(section_label("ADD NEW ROOM"))
        form_layout.addSpacing(6)

        row = QHBoxLayout()
        self.room_name_input = QLineEdit(); self.room_name_input.setPlaceholderText("Room Name (e.g. CS-101)")
        self.room_capacity_input = QLineEdit(); self.room_capacity_input.setPlaceholderText("Capacity")
        self.room_type_input = QComboBox(); self.room_type_input.addItems(["Normal", "Lab"])

        add_btn = make_btn("＋  Add Room", "success")
        add_btn.clicked.connect(self.add_room)
        self.admin_only_widgets.append(add_btn)

        del_btn = make_btn("✕  Delete Selected", "danger")
        del_btn.clicked.connect(self.delete_selected_room)
        self.admin_only_widgets.append(del_btn)

        for w in [self.room_name_input, self.room_capacity_input, self.room_type_input]:
            row.addWidget(w)
        row.addWidget(add_btn)
        row.addWidget(del_btn)
        form_layout.addLayout(row)
        layout.addWidget(form_frame)

        self.rooms_table = QTableWidget()
        self.rooms_table.setColumnCount(3)
        self.rooms_table.setHorizontalHeaderLabels(["Room Name", "Capacity", "Type"])
        self.rooms_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.rooms_table.setAlternatingRowColors(True)
        self.rooms_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.rooms_table)
        return page

    def add_room(self):
        name = self.room_name_input.text().strip()
        cap = self.room_capacity_input.text().strip()
        rtype = self.room_type_input.currentText()
        if not self.valid_text(name):
            QMessageBox.warning(self, "Error", "Room name must be 1–50 characters."); return
        if not cap.isdigit() or int(cap) <= 0 or int(cap) > 1000:
            QMessageBox.warning(self, "Error", "Capacity must be between 1 and 1000."); return
        try:
            with self.connect_db() as conn:
                conn.execute("INSERT INTO rooms (name, capacity, type) VALUES (?, ?, ?)", (name, int(cap), rtype))
            self.log_action(f"Added room: {name}")
            self.room_name_input.clear(); self.room_capacity_input.clear()
            self.load_rooms(); self.load_visual_map(); self.load_dashboard()
            self._set_status(f"Room '{name}' added.")
        except sqlite3.IntegrityError:
            QMessageBox.warning(self, "Error", "Room name already exists.")

    def delete_selected_room(self):
        if self.current_role != "admin":
            QMessageBox.warning(self, "Access Denied", "Only admin can delete."); return
        row = self.rooms_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Error", "Select a row first."); return
        name = self.rooms_table.item(row, 0).text()
        if QMessageBox.question(self, "Confirm", f"Delete room '{name}'?") != QMessageBox.StandardButton.Yes:
            return
        with self.connect_db() as conn:
            conn.execute("DELETE FROM rooms WHERE name = ?", (name,))
            conn.execute("DELETE FROM schedule WHERE room = ?", (name,))
        self.log_action(f"Deleted room: {name}")
        self.load_rooms(); self.load_schedule(); self.load_visual_map(); self.load_dashboard(); self.load_audit_logs()
        self._set_status(f"Room '{name}' deleted.")

    def load_rooms(self):
        with self.connect_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT name, capacity, type FROM rooms ORDER BY name")
            rows = cur.fetchall()
        self.rooms_table.setRowCount(len(rows))
        for ri, rd in enumerate(rows):
            for ci, v in enumerate(rd):
                item = QTableWidgetItem(str(v))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.rooms_table.setItem(ri, ci, item)

    # ─── CLASSES ───────────────────────────────────────────
    def _build_classes_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)

        lbl = QLabel("Manage Classes")
        lbl.setStyleSheet("font-size: 20px; font-weight: 800;")
        layout.addWidget(lbl)

        form_frame = QFrame(); form_frame.setObjectName("card")
        form_layout = QVBoxLayout(form_frame)
        form_layout.addWidget(section_label("ADD NEW CLASS"))
        form_layout.addSpacing(6)

        row = QHBoxLayout()
        self.subject_input = QLineEdit(); self.subject_input.setPlaceholderText("Subject")
        self.students_input = QLineEdit(); self.students_input.setPlaceholderText("No. of Students")
        self.required_type_input = QComboBox(); self.required_type_input.addItems(["Normal", "Lab"])
        self.timeslot_input = QComboBox(); self.timeslot_input.addItems(self.get_timeslots())

        add_btn = make_btn("＋  Add Class", "success")
        add_btn.clicked.connect(self.add_class)
        self.admin_only_widgets.append(add_btn)

        del_btn = make_btn("✕  Delete Selected", "danger")
        del_btn.clicked.connect(self.delete_selected_class)
        self.admin_only_widgets.append(del_btn)

        for w in [self.subject_input, self.students_input, self.required_type_input, self.timeslot_input]:
            row.addWidget(w)
        row.addWidget(add_btn)
        row.addWidget(del_btn)
        form_layout.addLayout(row)
        layout.addWidget(form_frame)

        self.classes_table = QTableWidget()
        self.classes_table.setColumnCount(4)
        self.classes_table.setHorizontalHeaderLabels(["Subject", "Students", "Required Type", "Time Slot"])
        self.classes_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.classes_table.setAlternatingRowColors(True)
        self.classes_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.classes_table)
        return page

    def add_class(self):
        sub = self.subject_input.text().strip()
        stu = self.students_input.text().strip()
        rtype = self.required_type_input.currentText()
        ts = self.timeslot_input.currentText()
        if not self.valid_text(sub):
            QMessageBox.warning(self, "Error", "Subject must be 1–50 characters."); return
        if not stu.isdigit() or int(stu) <= 0 or int(stu) > 1000:
            QMessageBox.warning(self, "Error", "Students must be 1–1000."); return
        with self.connect_db() as conn:
            conn.execute("INSERT INTO classes (subject, students, required_type, timeslot) VALUES (?, ?, ?, ?)",
                         (sub, int(stu), rtype, ts))
        self.log_action(f"Added class: {sub} at {ts}")
        self.subject_input.clear(); self.students_input.clear()
        self.load_classes(); self.load_dashboard(); self.load_audit_logs()
        self._set_status(f"Class '{sub}' added.")

    def delete_selected_class(self):
        if self.current_role != "admin":
            QMessageBox.warning(self, "Access Denied", "Only admin can delete."); return
        row = self.classes_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Error", "Select a row first."); return
        sub = self.classes_table.item(row, 0).text()
        stu = int(self.classes_table.item(row, 1).text())
        rtype = self.classes_table.item(row, 2).text()
        ts = self.classes_table.item(row, 3).text()
        if QMessageBox.question(self, "Confirm", f"Delete class '{sub}'?") != QMessageBox.StandardButton.Yes:
            return
        with self.connect_db() as conn:
            conn.execute("DELETE FROM classes WHERE subject=? AND students=? AND required_type=? AND timeslot=? LIMIT 1",
                         (sub, stu, rtype, ts))
            conn.execute("DELETE FROM schedule WHERE subject=? AND students=? AND timeslot=?", (sub, stu, ts))
        self.log_action(f"Deleted class: {sub}")
        self.load_classes(); self.load_schedule(); self.load_visual_map(); self.load_dashboard(); self.load_audit_logs()
        self._set_status(f"Class '{sub}' deleted.")

    def load_classes(self):
        with self.connect_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT subject, students, required_type, timeslot FROM classes ORDER BY timeslot")
            rows = cur.fetchall()
        self.classes_table.setRowCount(len(rows))
        for ri, rd in enumerate(rows):
            for ci, v in enumerate(rd):
                item = QTableWidgetItem(str(v))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.classes_table.setItem(ri, ci, item)

    # ─── SCHEDULE ──────────────────────────────────────────
    def _build_schedule_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)

        lbl = QLabel("AI Classroom Allocation")
        lbl.setStyleSheet("font-size: 20px; font-weight: 800;")
        layout.addWidget(lbl)

        btn_frame = QFrame(); btn_frame.setObjectName("card")
        btn_layout = QHBoxLayout(btn_frame)
        btn_layout.setContentsMargins(12, 10, 12, 10)

        gen_btn = make_btn("🤖  Generate AI Allocation", "success")
        gen_btn.clicked.connect(self.generate_schedule)
        self.admin_only_widgets.append(gen_btn)

        clr_btn = make_btn("🗑  Clear Schedule", "danger")
        clr_btn.clicked.connect(self.clear_schedule)
        self.admin_only_widgets.append(clr_btn)

        pdf_btn = make_btn("📄  Export PDF Report")
        pdf_btn.clicked.connect(self.export_pdf_report)

        self.utilization_label = QLabel("Overall utilization will appear here after allocation.")
        self.utilization_label.setStyleSheet(f"color: {PALETTE['accent2']}; font-weight: 700; font-size: 13px;")

        btn_layout.addWidget(gen_btn)
        btn_layout.addWidget(clr_btn)
        btn_layout.addWidget(pdf_btn)
        btn_layout.addStretch()
        btn_layout.addWidget(self.utilization_label)

        layout.addWidget(btn_frame)

        self.schedule_table = QTableWidget()
        self.schedule_table.setColumnCount(6)
        self.schedule_table.setHorizontalHeaderLabels(["Subject", "Room", "Time Slot", "Students", "Capacity", "Wasted Seats"])
        self.schedule_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.schedule_table.setAlternatingRowColors(True)
        self.schedule_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.schedule_table)
        return page

    def generate_schedule(self):
        allocs, unalloc = self.calculate_allocations()
        with self.connect_db() as conn:
            conn.execute("DELETE FROM schedule")
            for item in allocs:
                conn.execute("INSERT INTO schedule (subject, room, timeslot, students, capacity, wasted_seats) VALUES (?, ?, ?, ?, ?, ?)",
                             (item["subject"], item["room"], item["timeslot"], item["students"], item["capacity"], item["wasted"]))
        self.log_action("Generated AI classroom allocation")
        self.load_schedule(); self.load_visual_map(); self.load_dashboard(); self.load_audit_logs()
        self.load_conflicts()
        if unalloc:
            QMessageBox.warning(self, "Partial Allocation", "Could not allocate:\n" + "\n".join(unalloc))
        else:
            QMessageBox.information(self, "Success", f"All {len(allocs)} classes allocated successfully!")
        self._set_status(f"Allocation done. {len(allocs)} allocated, {len(unalloc)} unallocated.")

    def clear_schedule(self):
        if QMessageBox.question(self, "Confirm", "Clear all schedule entries?") != QMessageBox.StandardButton.Yes:
            return
        with self.connect_db() as conn:
            conn.execute("DELETE FROM schedule")
        self.load_schedule(); self.load_visual_map(); self.load_dashboard()
        self._set_status("Schedule cleared.")

    def load_schedule(self):
        with self.connect_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT subject, room, timeslot, students, capacity, wasted_seats FROM schedule ORDER BY timeslot")
            rows = cur.fetchall()
        self.schedule_table.setRowCount(len(rows))
        for ri, rd in enumerate(rows):
            for ci, v in enumerate(rd):
                item = QTableWidgetItem(str(v))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if ci == 5:  # wasted seats
                    item.setForeground(QColor(PALETTE['red']) if int(v) > 10 else QColor(PALETTE['green']))
                self.schedule_table.setItem(ri, ci, item)
        self.update_utilization()

    def update_utilization(self):
        with self.connect_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT SUM(students), SUM(capacity) FROM schedule")
            res = cur.fetchone()
        used = res[0] or 0
        cap = res[1] or 0
        if cap == 0:
            self.utilization_label.setText("No allocation data yet."); return
        util = used / cap * 100
        self.utilization_label.setText(f"🎯 Utilization: {util:.1f}%  |  Used: {used}  |  Capacity: {cap}")

    def calculate_allocations(self, only_timeslot=None):
        with self.connect_db() as conn:
            cur = conn.cursor()
            if only_timeslot:
                cur.execute("SELECT subject, students, required_type, timeslot FROM classes WHERE timeslot=? ORDER BY students DESC", (only_timeslot,))
            else:
                cur.execute("SELECT subject, students, required_type, timeslot FROM classes ORDER BY students DESC")
            classes = cur.fetchall()
            cur.execute("SELECT name, capacity, type FROM rooms ORDER BY capacity ASC")
            rooms = cur.fetchall()

        used_rooms = set()
        allocations = []
        unallocated = []

        for subject, students, required_type, timeslot in classes:
            best_room = None
            min_waste = None
            for rname, cap, rtype in rooms:
                key = (rname, timeslot)
                if key in used_rooms: continue
                if rtype != required_type: continue
                if cap < students: continue
                wasted = cap - students
                if min_waste is None or wasted < min_waste:
                    min_waste = wasted
                    best_room = (rname, cap, wasted)
            if best_room:
                used_rooms.add((best_room[0], timeslot))
                allocations.append({"subject": subject, "room": best_room[0], "timeslot": timeslot,
                                    "students": students, "capacity": best_room[1], "wasted": best_room[2]})
            else:
                unallocated.append(subject)
        return allocations, unallocated

    # ─── SEARCH ────────────────────────────────────────────
    def _build_search_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)

        lbl = QLabel("Search & Filter Timetable")
        lbl.setStyleSheet("font-size: 20px; font-weight: 800;")
        layout.addWidget(lbl)

        form_frame = QFrame(); form_frame.setObjectName("card")
        fl = QVBoxLayout(form_frame)
        fl.addWidget(section_label("SEARCH SCHEDULE"))
        fl.addSpacing(6)

        row = QHBoxLayout()
        self.search_subject = QLineEdit(); self.search_subject.setPlaceholderText("Filter by Subject…")
        self.search_room = QLineEdit(); self.search_room.setPlaceholderText("Filter by Room…")
        self.search_slot = QComboBox()
        self.search_slot.addItem("All Time Slots")
        self.search_slot.addItems(self.get_timeslots())

        search_btn = make_btn("🔍  Search")
        search_btn.clicked.connect(self.run_search)
        reset_btn = make_btn("✕  Reset", "secondary")
        reset_btn.clicked.connect(self.reset_search)

        for w in [self.search_subject, self.search_room, self.search_slot, search_btn, reset_btn]:
            row.addWidget(w)
        fl.addLayout(row)
        layout.addWidget(form_frame)

        self.search_result_label = QLabel("Enter criteria and click Search.")
        self.search_result_label.setStyleSheet(f"color: {PALETTE['text_muted']}; font-size: 12px;")
        layout.addWidget(self.search_result_label)

        self.search_table = QTableWidget()
        self.search_table.setColumnCount(6)
        self.search_table.setHorizontalHeaderLabels(["Subject", "Room", "Time Slot", "Students", "Capacity", "Wasted Seats"])
        self.search_table.setAlternatingRowColors(True)
        self.search_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.search_table)

        # Also connect real-time filter
        self.search_subject.textChanged.connect(self.run_search)
        self.search_room.textChanged.connect(self.run_search)
        self.search_slot.currentIndexChanged.connect(self.run_search)

        return page

    def run_search(self):
        sub_q = self.search_subject.text().strip().lower()
        room_q = self.search_room.text().strip().lower()
        slot_q = self.search_slot.currentText()

        query = "SELECT subject, room, timeslot, students, capacity, wasted_seats FROM schedule WHERE 1=1"
        params = []
        if sub_q:
            query += " AND LOWER(subject) LIKE ?"; params.append(f"%{sub_q}%")
        if room_q:
            query += " AND LOWER(room) LIKE ?"; params.append(f"%{room_q}%")
        if slot_q != "All Time Slots":
            query += " AND timeslot = ?"; params.append(slot_q)
        query += " ORDER BY timeslot"

        with self.connect_db() as conn:
            cur = conn.cursor()
            cur.execute(query, params)
            rows = cur.fetchall()

        self.search_table.setRowCount(len(rows))
        for ri, rd in enumerate(rows):
            for ci, v in enumerate(rd):
                item = QTableWidgetItem(str(v))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.search_table.setItem(ri, ci, item)

        self.search_result_label.setText(f"Found {len(rows)} result(s).")

    def reset_search(self):
        self.search_subject.clear()
        self.search_room.clear()
        self.search_slot.setCurrentIndex(0)
        self.search_table.setRowCount(0)
        self.search_result_label.setText("Search reset.")

    # ─── CONFLICTS ─────────────────────────────────────────
    def _build_conflict_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)

        lbl = QLabel("Conflict Detection")
        lbl.setStyleSheet("font-size: 20px; font-weight: 800;")
        layout.addWidget(lbl)

        desc = QLabel("Shows classes that could NOT be allocated and the reason why.")
        desc.setStyleSheet(f"color: {PALETTE['text_muted']}; font-size: 13px;")
        layout.addWidget(desc)

        refresh_btn = make_btn("↻  Detect Conflicts")
        refresh_btn.setFixedWidth(180)
        refresh_btn.clicked.connect(self.load_conflicts)
        layout.addWidget(refresh_btn)

        self.conflict_summary = QLabel("")
        self.conflict_summary.setStyleSheet(f"color: {PALETTE['yellow']}; font-weight: 700; font-size: 13px;")
        layout.addWidget(self.conflict_summary)

        self.conflict_table = QTableWidget()
        self.conflict_table.setColumnCount(5)
        self.conflict_table.setHorizontalHeaderLabels(["Subject", "Students", "Required Type", "Time Slot", "Reason for Failure"])
        self.conflict_table.setAlternatingRowColors(True)
        hdr = self.conflict_table.horizontalHeader()
        hdr.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        for i in range(4):
            hdr.setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.conflict_table)
        return page

    def load_conflicts(self):
        with self.connect_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT subject, students, required_type, timeslot FROM classes ORDER BY students DESC")
            classes = cur.fetchall()
            cur.execute("SELECT name, capacity, type FROM rooms ORDER BY capacity ASC")
            rooms = cur.fetchall()
            cur.execute("SELECT subject, timeslot FROM schedule")
            allocated = {(r[0], r[1]) for r in cur.fetchall()}
            cur.execute("SELECT room, timeslot FROM schedule")
            used_rooms_db = {(r[0], r[1]) for r in cur.fetchall()}

        conflicts = []
        for subject, students, required_type, timeslot in classes:
            if (subject, timeslot) in allocated:
                continue  # already allocated OK

            # Diagnose reason
            matching_type = [r for r in rooms if r[2] == required_type]
            if not matching_type:
                reason = f"No {required_type} rooms exist in the system"
            else:
                available = [r for r in matching_type if (r[0], timeslot) not in used_rooms_db]
                if not available:
                    reason = f"All {required_type} rooms are booked at {timeslot}"
                else:
                    big_enough = [r for r in available if r[1] >= students]
                    if not big_enough:
                        max_cap = max(r[1] for r in available)
                        reason = f"Largest available {required_type} room seats {max_cap}, need {students}"
                    else:
                        reason = "Unknown conflict (run allocation first)"

            conflicts.append((subject, students, required_type, timeslot, reason))

        self.conflict_table.setRowCount(len(conflicts))
        for ri, (sub, stu, rtype, ts, reason) in enumerate(conflicts):
            for ci, v in enumerate([sub, stu, rtype, ts, reason]):
                item = QTableWidgetItem(str(v))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if ci != 4 else Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                if ci == 4:
                    item.setForeground(QColor(PALETTE['red']))
                self.conflict_table.setItem(ri, ci, item)

        if conflicts:
            self.conflict_summary.setText(f"⚠️  {len(conflicts)} unallocated class(es) detected.")
        else:
            self.conflict_summary.setStyleSheet(f"color: {PALETTE['green']}; font-weight: 700; font-size: 13px;")
            self.conflict_summary.setText("✓  No conflicts found — all classes are allocated!")

    # ─── VISUAL MAP ────────────────────────────────────────
    def _build_visual_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)

        lbl = QLabel("Live Classroom Map")
        lbl.setStyleSheet("font-size: 20px; font-weight: 800;")
        layout.addWidget(lbl)

        ctrl_frame = QFrame(); ctrl_frame.setObjectName("card")
        ctrl_layout = QHBoxLayout(ctrl_frame)
        ctrl_layout.setContentsMargins(12, 8, 12, 8)

        ctrl_layout.addWidget(QLabel("Time Slot:"))
        self.visual_timeslot = QComboBox()
        self.visual_timeslot.addItems(self.get_timeslots())
        self.visual_timeslot.currentIndexChanged.connect(self.load_visual_map)

        refresh_btn = make_btn("↻  Refresh", "secondary")
        refresh_btn.clicked.connect(self.load_visual_map)

        sim_btn = make_btn("▶  Run Simulation")
        sim_btn.clicked.connect(self.start_visual_simulation)
        self.admin_only_widgets.append(sim_btn)

        self.simulation_status = QLabel("Ready")
        self.simulation_status.setStyleSheet(f"color: {PALETTE['accent2']}; font-weight: 700;")

        legend = QLabel("■ ≥80% Efficient   ■ ≥50% Moderate   ■ <50% High Waste   ■ Empty")
        legend.setStyleSheet(f"""
            color: {PALETTE['text_muted']}; font-size: 11px;
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 {PALETTE['green']}, stop:0.33 {PALETTE['yellow']},
                stop:0.66 {PALETTE['red']}, stop:1 #555555);
            -webkit-background-clip: text;
        """)

        ctrl_layout.addWidget(self.visual_timeslot)
        ctrl_layout.addWidget(refresh_btn)
        ctrl_layout.addWidget(sim_btn)
        ctrl_layout.addStretch()
        ctrl_layout.addWidget(self.simulation_status)
        layout.addWidget(ctrl_frame)

        legend2 = QLabel("🟢 ≥80% Efficient  🟡 ≥50% Moderate  🔴 <50% High Waste  ⬛ Empty")
        legend2.setStyleSheet(f"font-size: 12px; color: {PALETTE['text_muted']};")
        layout.addWidget(legend2)

        self.map_area = QScrollArea()
        self.map_area.setWidgetResizable(True)
        self.map_container = QWidget()
        self.map_grid = QGridLayout(self.map_container)
        self.map_grid.setSpacing(12)
        self.map_area.setWidget(self.map_container)
        layout.addWidget(self.map_area)
        return page

    def load_visual_map(self):
        if not hasattr(self, "map_grid"): return
        while self.map_grid.count():
            item = self.map_grid.takeAt(0)
            if item.widget(): item.widget().deleteLater()

        selected_slot = self.visual_timeslot.currentText()
        with self.connect_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT name, capacity, type FROM rooms ORDER BY name")
            rooms = cur.fetchall()
            cur.execute("SELECT subject, room, students, capacity, wasted_seats FROM schedule WHERE timeslot=?", (selected_slot,))
            sched = cur.fetchall()

        alloc_map = {}
        for sub, room, stu, cap, wasted in sched:
            alloc_map[room] = {"subject": sub, "students": stu, "capacity": cap, "wasted": wasted}

        row, col = 0, 0
        for rname, cap, rtype in rooms:
            data = alloc_map.get(rname)
            if data:
                usage = data["students"] / data["capacity"] * 100
                if usage >= 80:
                    color, border, status, icon = "#0f3d27", PALETTE['green'], "Efficient", "🟢"
                elif usage >= 50:
                    color, border, status, icon = "#3d2e0f", PALETTE['yellow'], "Moderate", "🟡"
                else:
                    color, border, status, icon = "#3d0f0f", PALETTE['red'], "High Waste", "🔴"
                text = (f"<b>{rname}</b><br><small style='color:#888'>{rtype}</small><br><br>"
                        f"<b>{data['subject']}</b><br>"
                        f"{data['students']}/{data['capacity']} seats<br>"
                        f"Wasted: {data['wasted']}<br>{icon} {status}")
            else:
                color, border = "#1a1a2e", "#2a2a45"
                text = (f"<b>{rname}</b><br><small style='color:#888'>{rtype}</small><br><br>"
                        f"⬛ EMPTY<br>0/{cap} seats")

            card = QFrame()
            card.setStyleSheet(f"""
                QFrame {{
                    background-color: {color};
                    border: 2px solid {border};
                    border-radius: 14px;
                    padding: 8px;
                }}
                QFrame:hover {{
                    border-color: {PALETTE['accent']};
                }}
            """)
            cl = QVBoxLayout(card)
            lbl = QLabel(text)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet("font-size: 13px; color: white; line-height: 1.5;")
            cl.addWidget(lbl)
            card.setMinimumSize(190, 175)
            self.map_grid.addWidget(card, row, col)
            col += 1
            if col == 4:
                col = 0; row += 1

    def start_visual_simulation(self):
        selected_slot = self.visual_timeslot.currentText()
        allocations, unallocated = self.calculate_allocations(only_timeslot=selected_slot)
        if not allocations:
            QMessageBox.warning(self, "No Classes", "No classes found for this time slot."); return
        with self.connect_db() as conn:
            conn.execute("DELETE FROM schedule WHERE timeslot=?", (selected_slot,))
        self.simulation_steps = allocations
        self.current_step = 0
        self.load_visual_map()
        self.simulation_status.setText("▶ Simulation running…")
        QTimer.singleShot(700, self.run_next_simulation_step)

    def run_next_simulation_step(self):
        if self.current_step >= len(self.simulation_steps):
            self.simulation_status.setText("✓ Simulation complete.")
            self.load_schedule(); self.load_visual_map(); self.load_dashboard()
            return
        item = self.simulation_steps[self.current_step]
        with self.connect_db() as conn:
            conn.execute("INSERT INTO schedule (subject, room, timeslot, students, capacity, wasted_seats) VALUES (?, ?, ?, ?, ?, ?)",
                         (item["subject"], item["room"], item["timeslot"], item["students"], item["capacity"], item["wasted"]))
        self.current_step += 1
        self.simulation_status.setText(f"Step {self.current_step}: {item['subject']} → {item['room']}")
        self.load_visual_map()
        QTimer.singleShot(900, self.run_next_simulation_step)

    # ─── USERS ─────────────────────────────────────────────
    def _build_users_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)

        lbl = QLabel("User Management")
        lbl.setStyleSheet("font-size: 20px; font-weight: 800;")
        layout.addWidget(lbl)

        desc = QLabel("Admins can add/delete/manage users. Viewers can only view Dashboard, Search, and AI Allocation tabs.")
        desc.setStyleSheet(f"color: {PALETTE['text_muted']}; font-size: 12px;")
        layout.addWidget(desc)

        form_frame = QFrame(); form_frame.setObjectName("card")
        fl = QVBoxLayout(form_frame)
        fl.addWidget(section_label("CREATE USER"))
        fl.addSpacing(6)

        row = QHBoxLayout()
        self.new_user_name = QLineEdit(); self.new_user_name.setPlaceholderText("Username")
        self.new_user_pass = QLineEdit(); self.new_user_pass.setPlaceholderText("Password (min 8 chars)")
        self.new_user_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.new_user_role = QComboBox(); self.new_user_role.addItems(["viewer", "admin"])

        add_user_btn = make_btn("＋  Create User", "success")
        add_user_btn.clicked.connect(self.create_user)
        self.admin_only_widgets.append(add_user_btn)

        del_user_btn = make_btn("✕  Delete Selected", "danger")
        del_user_btn.clicked.connect(self.delete_selected_user)
        self.admin_only_widgets.append(del_user_btn)

        for w in [self.new_user_name, self.new_user_pass, self.new_user_role, add_user_btn, del_user_btn]:
            row.addWidget(w)
        fl.addLayout(row)
        layout.addWidget(form_frame)

        self.users_table = QTableWidget()
        self.users_table.setColumnCount(2)
        self.users_table.setHorizontalHeaderLabels(["Username", "Role"])
        self.users_table.setAlternatingRowColors(True)
        self.users_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.users_table)

        refresh_users_btn = make_btn("↻  Refresh", "secondary")
        refresh_users_btn.setFixedWidth(120)
        refresh_users_btn.clicked.connect(self.load_users)
        layout.addWidget(refresh_users_btn)

        self.load_users()
        return page

    def create_user(self):
        if self.current_role != "admin":
            QMessageBox.warning(self, "Access Denied", "Admin only."); return
        name = self.new_user_name.text().strip()
        pwd = self.new_user_pass.text()
        role = self.new_user_role.currentText()
        if not self.valid_text(name):
            QMessageBox.warning(self, "Error", "Username must be 1–50 characters."); return
        if len(pwd) < 8:
            QMessageBox.warning(self, "Error", "Password must be at least 8 characters."); return
        ph, salt = self.hash_password(pwd)
        try:
            with self.connect_db() as conn:
                conn.execute("INSERT INTO users (username, password_hash, salt, role) VALUES (?, ?, ?, ?)",
                             (name, ph, salt, role))
            self.log_action(f"Created user: {name} ({role})")
            self.new_user_name.clear(); self.new_user_pass.clear()
            self.load_users(); self.load_audit_logs()
            self._set_status(f"User '{name}' created.")
        except sqlite3.IntegrityError:
            QMessageBox.warning(self, "Error", "Username already exists.")

    def delete_selected_user(self):
        if self.current_role != "admin":
            QMessageBox.warning(self, "Access Denied", "Admin only."); return
        row = self.users_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Error", "Select a user row first."); return
        name = self.users_table.item(row, 0).text()
        if name == self.current_user:
            QMessageBox.warning(self, "Error", "You cannot delete your own account."); return
        if QMessageBox.question(self, "Confirm", f"Delete user '{name}'?") != QMessageBox.StandardButton.Yes:
            return
        with self.connect_db() as conn:
            conn.execute("DELETE FROM users WHERE username=?", (name,))
        self.log_action(f"Deleted user: {name}")
        self.load_users(); self.load_audit_logs()
        self._set_status(f"User '{name}' deleted.")

    def load_users(self):
        with self.connect_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT username, role FROM users ORDER BY role, username")
            rows = cur.fetchall()
        self.users_table.setRowCount(len(rows))
        for ri, (u, r) in enumerate(rows):
            item_u = QTableWidgetItem(u)
            item_u.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_r = QTableWidgetItem(r)
            item_r.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_r.setForeground(QColor(PALETTE['accent']) if r == "admin" else QColor(PALETTE['accent2']))
            self.users_table.setItem(ri, 0, item_u)
            self.users_table.setItem(ri, 1, item_r)

    # ─── BACKUP ────────────────────────────────────────────
    def _build_backup_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)

        lbl = QLabel("Backup & Restore")
        lbl.setStyleSheet("font-size: 20px; font-weight: 800;")
        layout.addWidget(lbl)

        desc = QLabel("Backup creates a copy of the database. Restore replaces the current database from a backup file.")
        desc.setStyleSheet(f"color: {PALETTE['text_muted']}; font-size: 12px;")
        layout.addWidget(desc)

        # Backup section
        bk_frame = QFrame(); bk_frame.setObjectName("card")
        bk_layout = QVBoxLayout(bk_frame)
        bk_layout.addWidget(section_label("BACKUP DATABASE"))
        bk_layout.addSpacing(8)

        bk_row = QHBoxLayout()
        bk_btn = make_btn("💾  Save Backup Now", "success")
        bk_btn.setMinimumHeight(44)
        bk_btn.clicked.connect(self.backup_database)
        self.admin_only_widgets.append(bk_btn)
        bk_row.addWidget(bk_btn)
        bk_row.addStretch()
        bk_layout.addLayout(bk_row)

        self.backup_log = QTextEdit()
        self.backup_log.setReadOnly(True)
        self.backup_log.setMaximumHeight(100)
        self.backup_log.setPlaceholderText("Backup actions will appear here…")
        bk_layout.addWidget(self.backup_log)
        layout.addWidget(bk_frame)

        # Restore section
        rs_frame = QFrame(); rs_frame.setObjectName("card")
        rs_layout = QVBoxLayout(rs_frame)
        rs_layout.addWidget(section_label("RESTORE DATABASE"))
        rs_layout.addSpacing(8)

        rs_warn = QLabel("⚠️  Restoring will OVERWRITE all current data. Make sure you have a recent backup first.")
        rs_warn.setStyleSheet(f"color: {PALETTE['yellow']}; font-size: 12px; font-weight: 600;")
        rs_layout.addWidget(rs_warn)

        rs_row = QHBoxLayout()
        rs_btn = make_btn("📂  Choose Backup File & Restore", "danger")
        rs_btn.setMinimumHeight(44)
        rs_btn.clicked.connect(self.restore_database)
        self.admin_only_widgets.append(rs_btn)
        rs_row.addWidget(rs_btn)
        rs_row.addStretch()
        rs_layout.addLayout(rs_row)
        layout.addWidget(rs_frame)
        layout.addStretch()
        return page

    def backup_database(self):
        if self.current_role != "admin":
            QMessageBox.warning(self, "Access Denied", "Admin only."); return
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"classroom_backup_{timestamp}.db"
        path, _ = QFileDialog.getSaveFileName(self, "Save Backup", default_name, "SQLite Database (*.db)")
        if not path: return
        try:
            shutil.copy2(DB_NAME, path)
            msg = f"[{datetime.now().strftime('%H:%M:%S')}] Backup saved: {path}"
            self.backup_log.append(msg)
            self.log_action(f"Database backup created: {path}")
            self.load_audit_logs()
            QMessageBox.information(self, "Backup Successful", f"Backup saved to:\n{path}")
            self._set_status("Backup saved.")
        except Exception as e:
            QMessageBox.critical(self, "Backup Failed", str(e))

    def restore_database(self):
        if self.current_role != "admin":
            QMessageBox.warning(self, "Access Denied", "Admin only."); return
        path, _ = QFileDialog.getOpenFileName(self, "Select Backup File", "", "SQLite Database (*.db)")
        if not path: return
        confirm = QMessageBox.warning(self, "Confirm Restore",
                                      f"This will REPLACE all current data with:\n{path}\n\nAre you sure?",
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if confirm != QMessageBox.StandardButton.Yes: return
        try:
            # Validate it's a proper SQLite db
            with sqlite3.connect(path) as test:
                test.cursor().execute("SELECT name FROM sqlite_master WHERE type='table'")
            shutil.copy2(path, DB_NAME)
            msg = f"[{datetime.now().strftime('%H:%M:%S')}] Restored from: {path}"
            self.backup_log.append(msg)
            self.log_action(f"Database restored from: {path}")
            self._load_all()
            QMessageBox.information(self, "Restore Successful", "Database restored successfully.")
            self._set_status("Database restored.")
        except Exception as e:
            QMessageBox.critical(self, "Restore Failed", str(e))

    # ─── AUDIT ─────────────────────────────────────────────
    def _build_audit_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)

        lbl = QLabel("Security Audit Logs")
        lbl.setStyleSheet("font-size: 20px; font-weight: 800;")
        layout.addWidget(lbl)

        ctrl_row = QHBoxLayout()
        refresh_btn = make_btn("↻  Refresh Logs", "secondary")
        refresh_btn.clicked.connect(self.load_audit_logs)

        self.audit_filter = QLineEdit()
        self.audit_filter.setPlaceholderText("Filter logs…")
        self.audit_filter.textChanged.connect(self._filter_audit)

        export_audit_btn = make_btn("📋  Export to TXT")
        export_audit_btn.clicked.connect(self.export_audit_txt)

        ctrl_row.addWidget(refresh_btn)
        ctrl_row.addWidget(self.audit_filter)
        ctrl_row.addStretch()
        ctrl_row.addWidget(export_audit_btn)
        layout.addLayout(ctrl_row)

        self.audit_table = QTableWidget()
        self.audit_table.setColumnCount(4)
        self.audit_table.setHorizontalHeaderLabels(["Username", "Role", "Action", "Timestamp"])
        self.audit_table.setAlternatingRowColors(True)
        hdr = self.audit_table.horizontalHeader()
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        for i in [0, 1, 3]:
            hdr.setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.audit_table)
        return page

    def load_audit_logs(self):
        with self.connect_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT username, role, action, timestamp FROM audit_logs ORDER BY id DESC LIMIT 200")
            self._audit_rows = cur.fetchall()
        self._render_audit(self._audit_rows)

    def _filter_audit(self, text):
        if not hasattr(self, "_audit_rows"): return
        q = text.lower()
        filtered = [r for r in self._audit_rows if any(q in str(v).lower() for v in r)]
        self._render_audit(filtered)

    def _render_audit(self, rows):
        self.audit_table.setRowCount(len(rows))
        for ri, rd in enumerate(rows):
            for ci, v in enumerate(rd):
                item = QTableWidgetItem(str(v))
                if ci == 1:
                    item.setForeground(QColor(PALETTE['accent']) if v == "admin" else QColor(PALETTE['accent2']))
                self.audit_table.setItem(ri, ci, item)

    def export_audit_txt(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export Audit Log", "audit_log.txt", "Text Files (*.txt)")
        if not path: return
        with self.connect_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT username, role, action, timestamp FROM audit_logs ORDER BY id DESC")
            rows = cur.fetchall()
        with open(path, "w") as f:
            f.write("SMART CLASSROOM SYSTEM — SECURITY AUDIT LOG\n")
            f.write(f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 80 + "\n\n")
            for u, r, a, t in rows:
                f.write(f"[{t}] [{r.upper():7s}] {u}: {a}\n")
        QMessageBox.information(self, "Exported", f"Audit log saved to:\n{path}")
        self._set_status("Audit log exported.")

    # ─── PDF EXPORT ────────────────────────────────────────
    def export_pdf_report(self):
        with self.connect_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT subject, room, timeslot, students, capacity, wasted_seats FROM schedule ORDER BY timeslot")
            schedule_rows = cur.fetchall()
            cur.execute("SELECT COUNT(*) FROM rooms"); total_rooms = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM classes"); total_classes = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM schedule"); allocated_classes = cur.fetchone()[0]
            cur.execute("SELECT SUM(students), SUM(capacity) FROM schedule"); result = cur.fetchone()
            cur.execute("SELECT username, role, action, timestamp FROM audit_logs ORDER BY id DESC LIMIT 20")
            audit_rows = cur.fetchall()

        if not schedule_rows:
            QMessageBox.warning(self, "No Data", "Generate allocation before exporting PDF."); return

        filename, _ = QFileDialog.getSaveFileName(self, "Save PDF Report", "classroom_allocation_report.pdf", "PDF Files (*.pdf)")
        if not filename: return

        used = result[0] or 0
        cap = result[1] or 0
        util = (used / cap * 100) if cap else 0
        unalloc = total_classes - allocated_classes

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=22, textColor=colors.HexColor('#6c63ff'),
                                     spaceAfter=6, alignment=TA_CENTER)
        h2_style = ParagraphStyle('H2', parent=styles['Heading2'], fontSize=14, textColor=colors.HexColor('#00d4aa'),
                                  spaceBefore=16, spaceAfter=6)
        body_style = ParagraphStyle('Body', parent=styles['Normal'], fontSize=10, textColor=colors.HexColor('#333333'),
                                    spaceAfter=4)
        small_style = ParagraphStyle('Small', parent=styles['Normal'], fontSize=9, textColor=colors.HexColor('#777777'))

        doc = SimpleDocTemplate(filename, pagesize=A4,
                                leftMargin=2*cm, rightMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)
        story = []

        # Title
        story.append(Paragraph("Smart Classroom Allocation Report", title_style))
        story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  |  By: {self.current_user}  ({self.current_role})", small_style))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#6c63ff')))
        story.append(Spacer(1, 12))

        # Summary stats table
        story.append(Paragraph("Executive Summary", h2_style))
        summary_data = [
            ["Metric", "Value"],
            ["Total Rooms", str(total_rooms)],
            ["Total Classes", str(total_classes)],
            ["Allocated Classes", str(allocated_classes)],
            ["Unallocated Classes", str(unalloc)],
            ["Used Seats", str(used)],
            ["Total Capacity", str(cap)],
            ["Overall Utilization", f"{util:.2f}%"],
        ]
        summary_table = Table(summary_data, colWidths=[8*cm, 8*cm])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6c63ff')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#f5f5ff'), colors.white]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cccccc')),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(summary_table)
        story.append(Spacer(1, 16))

        # Allocation table
        story.append(Paragraph("Full Allocation Timetable", h2_style))
        alloc_data = [["Subject", "Room", "Time Slot", "Students", "Capacity", "Wasted"]]
        for sub, room, ts, stu, cap2, wasted in schedule_rows:
            alloc_data.append([str(sub)[:20], str(room)[:12], str(ts), str(stu), str(cap2), str(wasted)])

        alloc_table = Table(alloc_data, colWidths=[5.5*cm, 3.5*cm, 3*cm, 2.3*cm, 2.3*cm, 2.3*cm])
        alloc_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a1a2e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#f0f0ff'), colors.white]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dddddd')),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
        ]))
        story.append(alloc_table)
        story.append(Spacer(1, 16))

        # Unallocated / conflicts
        with self.connect_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT subject, students, required_type, timeslot FROM classes ORDER BY students DESC")
            all_classes = cur.fetchall()
            cur.execute("SELECT subject, timeslot FROM schedule")
            alloc_set = {(r[0], r[1]) for r in cur.fetchall()}
        unalloc_list = [(s, n, t, ts) for s, n, t, ts in all_classes if (s, ts) not in alloc_set]

        if unalloc_list:
            story.append(Paragraph("Unallocated Classes", h2_style))
            ua_data = [["Subject", "Students", "Required Type", "Time Slot"]]
            for s, n, t, ts in unalloc_list:
                ua_data.append([s, str(n), t, ts])
            ua_table = Table(ua_data, colWidths=[5.5*cm, 3*cm, 4*cm, 4*cm])
            ua_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#ef4444')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#fff0f0'), colors.white]),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#ffcccc')),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
                ('TOPPADDING', (0, 0), (-1, -1), 5),
            ]))
            story.append(ua_table)
            story.append(Spacer(1, 16))

        # Security logs summary
        story.append(Paragraph("Recent Security Log (Last 20 Actions)", h2_style))
        audit_data = [["Username", "Role", "Action", "Timestamp"]]
        for u, r, a, t in audit_rows:
            audit_data.append([u, r, a[:40], t])
        audit_table = Table(audit_data, colWidths=[3.5*cm, 2.5*cm, 8*cm, 4.5*cm])
        audit_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#333355')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#f5f5ff'), colors.white]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cccccc')),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
        ]))
        story.append(audit_table)

        story.append(Spacer(1, 20))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#cccccc')))
        story.append(Paragraph("Security Notice: This report does not contain passwords, hashes, or salts.", small_style))

        doc.build(story)
        self.log_action("Exported enhanced PDF allocation report")
        self.load_audit_logs()
        QMessageBox.information(self, "PDF Exported", f"Report saved:\n{filename}")
        self._set_status("PDF exported.")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(GLOBAL_STYLE)
    window = SmartClassroomApp()
    sys.exit(app.exec())