#!/usr/bin/env python3
"""
Job Search Timer — A refined always-on-top productivity widget.
Ambient desk-lamp aesthetic. Non-distracting. PyQt5.
"""

import sys
import subprocess
import ctypes
import ctypes.util
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout, QHBoxLayout,
    QFrame, QGraphicsDropShadowEffect, QSizePolicy,
)
from PyQt5.QtCore import Qt, QTimer, QRectF
from PyQt5.QtGui import (
    QPainter, QColor, QPen, QFont, QConicalGradient,
    QBrush, QFontDatabase, QRadialGradient,
)


# ─── CONFIG ──────────────────────────────────────────────────────────────────
TIMER_MINUTES = 10
TIMER_SECONDS = TIMER_MINUTES * 60

# ─── PALETTE (muted, calm, translucent) ──────────────────────────────────────
class C:
    """Color palette — soft dark glass."""
    BG          = QColor(18, 18, 32, 230)       # translucent dark
    CARD        = QColor(24, 24, 42, 200)       # inner card
    SURFACE     = QColor(32, 32, 54, 180)       # elevated surface
    BORDER      = QColor(255, 255, 255, 18)     # subtle edge
    BORDER_HI   = QColor(255, 255, 255, 35)     # hover edge

    FG          = QColor(230, 230, 240)          # primary text
    FG_SEC      = QColor(140, 140, 170)          # secondary text
    FG_MUTED    = QColor(90, 90, 120)            # muted text / hints

    # Accent — soft indigo/lavender
    ACCENT      = QColor(120, 130, 230)
    ACCENT_DIM  = QColor(90, 100, 180)
    ACCENT_GLOW = QColor(130, 140, 255, 60)

    # Semantic
    GREEN       = QColor(80, 200, 130)
    AMBER       = QColor(230, 190, 80)
    ROSE        = QColor(230, 100, 120)
    GOLD        = QColor(240, 200, 90)

    # Ring
    RING_BG     = QColor(40, 40, 65, 120)
    RING_START  = QColor(120, 140, 255)
    RING_MID    = QColor(160, 120, 230)
    RING_END    = QColor(200, 140, 255)

    # Minimized
    MINI_BG     = QColor(22, 22, 38, 220)


MESSAGES = [
    "Your next opportunity is out there",
    "Consistency compounds",
    "Small steps, big results",
    "Stay in the flow",
    "You're building momentum",
    "Keep showing up",
    "Progress, not perfection",
]


# ─── HELPER: resolve font ───────────────────────────────────────────────────
_font_cache = {}
def _font(family, fallback, size, weight=QFont.Normal):
    key = (family, fallback, size, weight)
    if key not in _font_cache:
        fam = family if family in QFontDatabase().families() else fallback
        _font_cache[key] = QFont(fam, size, weight)
    return _font_cache[key]


# ─── CIRCULAR TIMER ─────────────────────────────────────────────────────────
class TimerRing(QWidget):
    """Draws the ambient circular progress ring + time digits."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(180, 180)
        self.progress  = 1.0
        self.time_text = "10:00"
        self.ring_color_start = C.RING_START
        self.ring_color_mid   = C.RING_MID
        self.ring_color_end   = C.RING_END
        self.glow_color       = C.RING_START

    def set_progress(self, progress, time_text):
        self.progress  = progress
        self.time_text = time_text
        self.update()

    def set_ring_colors(self, start, mid, end, glow=None):
        """Override ring colors (e.g. amber for idle mode)."""
        self.ring_color_start = start
        self.ring_color_mid   = mid
        self.ring_color_end   = end
        self.glow_color       = glow or start

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        cx, cy = 90, 90
        r = 72
        pen_w = 6

        # ── Soft inner glow (ambient lamp effect) ────────────────────────
        if self.progress > 0.001:
            glow = QRadialGradient(cx, cy, r + 20)
            gc = QColor(self.glow_color)
            gc.setAlpha(int(25 + 20 * self.progress))
            glow.setColorAt(0.0, gc)
            glow.setColorAt(0.6, QColor(0, 0, 0, 0))
            glow.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setBrush(QBrush(glow))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QRectF(cx - r - 20, cy - r - 20,
                                 (r + 20) * 2, (r + 20) * 2))

        # ── Background track ────────────────────────────────────────────
        p.setPen(QPen(C.RING_BG, pen_w, Qt.SolidLine, Qt.RoundCap))
        p.drawEllipse(QRectF(cx - r, cy - r, r * 2, r * 2))

        # ── Progress arc ────────────────────────────────────────────────
        if self.progress > 0.001:
            extent = self.progress * 360.0
            grad = QConicalGradient(cx, cy, 90)
            grad.setColorAt(0.0, self.ring_color_start)
            grad.setColorAt(0.4, self.ring_color_mid)
            grad.setColorAt(1.0, self.ring_color_end)
            p.setPen(QPen(QBrush(grad), pen_w, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(QRectF(cx - r, cy - r, r * 2, r * 2),
                      int(90 * 16), int(extent * 16))

        # ── Time digits (centered in circle) ────────────────────────────
        p.setFont(_font("SF Mono", "Menlo", 28, QFont.Bold))
        p.setPen(C.FG)
        p.drawText(QRectF(0, 0, 180, 180), Qt.AlignCenter, self.time_text)

        p.end()


# ─── MINI RING (collapsed state) ────────────────────────────────────────────
class MiniTimerRing(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(52, 52)
        self.progress  = 1.0
        self.time_text = "10m"

    def set_state(self, progress, time_text):
        self.progress  = progress
        self.time_text = time_text
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx, cy, r = 26, 26, 19

        # Glow
        if self.progress > 0.01:
            glow = QRadialGradient(cx, cy, r + 8)
            gc = QColor(C.RING_START)
            gc.setAlpha(int(20 * self.progress))
            glow.setColorAt(0.0, gc)
            glow.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setBrush(QBrush(glow))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QRectF(cx - r - 8, cy - r - 8, (r + 8) * 2, (r + 8) * 2))

        # Track
        p.setPen(QPen(C.RING_BG, 3, Qt.SolidLine, Qt.RoundCap))
        p.drawEllipse(QRectF(cx - r, cy - r, r * 2, r * 2))

        # Arc
        if self.progress > 0.001:
            p.setPen(QPen(C.RING_START, 3, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(QRectF(cx - r, cy - r, r * 2, r * 2),
                      int(90 * 16), int(self.progress * 360 * 16))

        # Label
        p.setPen(C.FG)
        p.setFont(_font("SF Pro Text", "Helvetica Neue", 10, QFont.Bold))
        p.drawText(QRectF(0, 0, 52, 52), Qt.AlignCenter, self.time_text)
        p.end()


# ─── SOFT BUTTON ─────────────────────────────────────────────────────────────
class SoftButton(QLabel):
    """Translucent pill button with gentle hover feedback."""

    def __init__(self, text, accent=False, parent=None):
        super().__init__(text, parent)
        self.is_accent = accent
        self._bg = C.ACCENT_DIM if accent else C.SURFACE
        self._fg = QColor(255, 255, 255) if accent else C.FG_SEC
        self._hover = False
        self.callback = None
        self.setAlignment(Qt.AlignCenter)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(40)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._apply()

    def set_state(self, text, bg=None, fg=None):
        self.setText(text)
        if bg: self._bg = bg
        if fg: self._fg = fg
        self._apply()

    def _apply(self):
        bg = self._bg.lighter(112) if self._hover else self._bg
        self.setStyleSheet(f"""
            QLabel {{
                background-color: rgba({bg.red()},{bg.green()},{bg.blue()},{bg.alpha()});
                color: rgba({self._fg.red()},{self._fg.green()},{self._fg.blue()},{self._fg.alpha()});
                border-radius: 12px;
                font-family: 'SF Pro Text', 'Helvetica Neue', sans-serif;
                font-size: 11px;
                font-weight: 600;
                letter-spacing: 1.5px;
                padding: 0px 14px;
                border: 1px solid rgba(255,255,255,8);
            }}
        """)

    def enterEvent(self, event):
        self._hover = True
        self._apply()

    def leaveEvent(self, event):
        self._hover = False
        self._apply()

    def mousePressEvent(self, event):
        if self.callback:
            self.callback()


# ─── WINDOW CONTROL BUTTON ──────────────────────────────────────────────────
class WinBtn(QLabel):
    """Tiny circular window button (close / minimize)."""

    def __init__(self, color, parent=None):
        super().__init__(parent)
        self.setFixedSize(13, 13)
        self.setCursor(Qt.PointingHandCursor)
        self._color = color
        self._hover = False
        self._apply()

    def _apply(self):
        c = self._color.lighter(130) if self._hover else self._color
        self.setStyleSheet(f"""
            QLabel {{
                background-color: {c.name()};
                border-radius: 6px;
                border: none;
            }}
        """)

    def enterEvent(self, e):
        self._hover = True
        self._apply()

    def leaveEvent(self, e):
        self._hover = False
        self._apply()


# ─── MAIN WIDGET ────────────────────────────────────────────────────────────
class JobTimerWidget(QWidget):
    def __init__(self):
        super().__init__()

        # State
        self.remaining   = TIMER_SECONDS
        self.is_running  = False
        self.is_paused   = False
        self.streak      = 0
        self.msg_index   = 0
        self.is_locked   = False
        self.is_on_top   = True
        self.is_mini     = False
        self.is_idle     = False
        self.idle_elapsed = 0          # seconds spent idle (counts up)
        self._drag_pos   = None
        self._pulse_on   = False

        # Window setup (no Qt.Tool — it hides window on focus loss on macOS)
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        _hide_from_dock()  # hide from Dock/Cmd+Tab via Cocoa API

        # Timers
        self.tick_timer = QTimer(self)
        self.tick_timer.setInterval(1000)
        self.tick_timer.timeout.connect(self._tick)

        self.idle_timer = QTimer(self)
        self.idle_timer.setInterval(1000)
        self.idle_timer.timeout.connect(self._idle_tick)

        self.pulse_timer = QTimer(self)
        self.pulse_timer.setInterval(800)
        self.pulse_timer.timeout.connect(self._pulse)

        self._build_ui()

        # Position: top-right, with some breathing room
        screen = QApplication.primaryScreen().geometry()
        self.move(screen.width() - 280, 50)
        self.show()

    # ─── BUILD ───────────────────────────────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        # ═══════════════════════════════════════════════════════════════
        #  EXPANDED VIEW
        # ═══════════════════════════════════════════════════════════════
        self.expanded = QFrame(self)
        self.expanded.setFixedSize(240, 310)
        self._set_expanded_style()

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(50)
        shadow.setColor(QColor(0, 0, 0, 100))
        shadow.setOffset(0, 10)
        self.expanded.setGraphicsEffect(shadow)

        layout = QVBoxLayout(self.expanded)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(0)

        # ── Title bar ────────────────────────────────────────────────
        titlebar = QHBoxLayout()
        titlebar.setContentsMargins(2, 0, 0, 0)
        titlebar.setSpacing(8)

        # Traffic-light dots
        self.dot_close = WinBtn(C.ROSE)
        self.dot_close.mousePressEvent = lambda e: QApplication.quit()
        titlebar.addWidget(self.dot_close)

        self.dot_mini = WinBtn(C.AMBER)
        self.dot_mini.mousePressEvent = lambda e: self._minimize()
        titlebar.addWidget(self.dot_mini)

        self.dot_lock = WinBtn(C.GREEN)
        self.dot_lock.mousePressEvent = lambda e: self._toggle_lock()
        titlebar.addWidget(self.dot_lock)

        self.dot_pin = WinBtn(C.ACCENT)
        self.dot_pin.mousePressEvent = lambda e: self._toggle_on_top()
        titlebar.addWidget(self.dot_pin)

        titlebar.addStretch()

        self.title_label = QLabel("JOB TIMER")
        self.title_label.setStyleSheet(f"""
            color: rgba({C.FG_MUTED.red()},{C.FG_MUTED.green()},{C.FG_MUTED.blue()},180);
            font-family: 'SF Pro Text', 'Helvetica Neue', sans-serif;
            font-size: 10px;
            font-weight: 600;
            letter-spacing: 3px;
            background: transparent;
            border: none;
        """)
        titlebar.addWidget(self.title_label)

        layout.addLayout(titlebar)
        layout.addSpacing(10)

        # ── Timer ring ───────────────────────────────────────────────
        ring_box = QHBoxLayout()
        ring_box.setAlignment(Qt.AlignCenter)
        self.timer_ring = TimerRing()
        ring_box.addWidget(self.timer_ring)
        layout.addLayout(ring_box)
        layout.addSpacing(10)

        # ── Buttons ──────────────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)

        self.start_btn = SoftButton("START", accent=True)
        self.start_btn.setFixedHeight(34)
        self.start_btn.callback = self._toggle_timer
        btn_row.addWidget(self.start_btn)

        self.idle_btn = SoftButton("IDLE", accent=False)
        self.idle_btn.setFixedHeight(34)
        self.idle_btn.callback = self._toggle_idle
        btn_row.addWidget(self.idle_btn)

        self.reset_btn = SoftButton("RESET", accent=False)
        self.reset_btn.setFixedHeight(34)
        self.reset_btn.callback = self._reset
        btn_row.addWidget(self.reset_btn)

        layout.addLayout(btn_row)
        layout.addSpacing(6)

        # ── Motivational line ────────────────────────────────────────
        self.msg_label = QLabel(MESSAGES[0])
        self.msg_label.setAlignment(Qt.AlignCenter)
        self.msg_label.setWordWrap(True)
        self.msg_label.setStyleSheet(f"""
            color: rgba({C.FG_MUTED.red()},{C.FG_MUTED.green()},{C.FG_MUTED.blue()},160);
            font-family: 'SF Pro Text', 'Helvetica Neue', sans-serif;
            font-size: 10px;
            font-style: italic;
            background: transparent;
            border: none;
            padding: 0 4px;
        """)
        layout.addWidget(self.msg_label)

        root.addWidget(self.expanded)

        # ═══════════════════════════════════════════════════════════════
        #  MINIMIZED VIEW
        # ═══════════════════════════════════════════════════════════════
        self.mini_frame = QFrame(self)
        self.mini_frame.setFixedSize(56, 56)
        self.mini_frame.setStyleSheet(f"""
            QFrame {{
                background-color: rgba({C.MINI_BG.red()},{C.MINI_BG.green()},{C.MINI_BG.blue()},{C.MINI_BG.alpha()});
                border-radius: 28px;
                border: 1px solid rgba(255,255,255,12);
            }}
        """)
        mini_shadow = QGraphicsDropShadowEffect()
        mini_shadow.setBlurRadius(25)
        mini_shadow.setColor(QColor(0, 0, 0, 80))
        mini_shadow.setOffset(0, 4)
        self.mini_frame.setGraphicsEffect(mini_shadow)
        self.mini_frame.setCursor(Qt.PointingHandCursor)
        self.mini_frame.mousePressEvent = lambda e: self._expand()

        ml = QVBoxLayout(self.mini_frame)
        ml.setContentsMargins(2, 2, 2, 2)
        self.mini_ring = MiniTimerRing()
        ml.addWidget(self.mini_ring)

        self.mini_frame.hide()
        root.addWidget(self.mini_frame)

        # Initial draw
        self._update_display()

    def _set_expanded_style(self, border_color=None):
        bc = border_color or "rgba(255,255,255,15)"
        self.expanded.setStyleSheet(f"""
            QFrame {{
                background-color: rgba({C.BG.red()},{C.BG.green()},{C.BG.blue()},{C.BG.alpha()});
                border-radius: 22px;
                border: 1px solid {bc};
            }}
        """)

    # ─── MINIMIZE / EXPAND ───────────────────────────────────────────────

    def _minimize(self):
        self.is_mini = True
        self.expanded.hide()
        self.mini_frame.show()

        pos = self.pos()
        screen = QApplication.primaryScreen().geometry()
        new_x = 8 if pos.x() + 150 < screen.width() // 2 else screen.width() - 64
        self.setFixedSize(56, 56)
        self.move(new_x, pos.y())
        self._update_mini()

    def _expand(self):
        self.is_mini = False
        self.mini_frame.hide()
        self.expanded.show()

        pos = self.pos()
        screen = QApplication.primaryScreen().geometry()
        new_x = min(pos.x(), screen.width() - 260)
        self.setFixedSize(240, 310)
        self.move(new_x, pos.y())
        self._update_display()

    def _update_mini(self):
        progress = self.remaining / TIMER_SECONDS
        mins = self.remaining // 60
        secs = self.remaining % 60
        txt = f"{mins}m" if mins > 0 else f"{secs}s"
        self.mini_ring.set_state(progress, txt)

    # ─── DRAG & LOCK ────────────────────────────────────────────────────

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and not self.is_locked:
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self._drag_pos and not self.is_locked:
            self.move(event.globalPos() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None

    def _toggle_lock(self):
        self.is_locked = not self.is_locked
        if self.is_locked:
            self.dot_lock._color = C.FG_MUTED
            self.dot_lock._apply()
        else:
            self.dot_lock._color = C.GREEN
            self.dot_lock._apply()

    def _toggle_on_top(self):
        self.is_on_top = not self.is_on_top
        pos = self.pos()
        if self.is_on_top:
            self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
            self.dot_pin._color = C.ACCENT
        else:
            self.setWindowFlags(self.windowFlags() & ~Qt.WindowStaysOnTopHint)
            self.dot_pin._color = C.FG_MUTED
        self.dot_pin._apply()
        self.move(pos)
        self.show()

    # ─── TIMER LOGIC ────────────────────────────────────────────────────

    def _toggle_timer(self):
        if self.is_idle:
            return  # ignore start/pause while idle
        if self.remaining == 0:
            self.remaining = TIMER_SECONDS
            self.pulse_timer.stop()
            self._set_expanded_style()
            self._start_timer()
            return
        if self.is_running:
            self._pause_timer()
        else:
            self._start_timer()

    def _start_timer(self):
        self.is_running = True
        self.is_paused  = False
        self.start_btn.set_state("PAUSE", bg=C.ROSE)
        self.tick_timer.start()

    def _pause_timer(self):
        self.is_running = False
        self.is_paused  = True
        self.tick_timer.stop()
        self.start_btn.set_state("RESUME", bg=C.ACCENT_DIM)
        self._update_display()

    def _reset(self):
        self.is_running = False
        self.is_paused  = False
        self.tick_timer.stop()
        self.pulse_timer.stop()
        self._set_expanded_style()
        self.remaining = TIMER_SECONDS
        self.start_btn.set_state("START", bg=C.ACCENT_DIM)
        # Also exit idle if active
        if self.is_idle:
            self.is_idle = False
            self.idle_elapsed = 0
            self.idle_timer.stop()
            self.idle_btn.set_state("IDLE", bg=C.SURFACE)
            self.timer_ring.set_ring_colors(C.RING_START, C.RING_MID, C.RING_END)
        self._update_display()

    # ─── IDLE MODE ─────────────────────────────────────────────────────

    def _toggle_idle(self):
        """Enter or exit idle mode.
        Enter: pauses the countdown, starts counting up from 0 (amber ring).
        Exit:  shows how long you were away, tells you to catch up, resets countdown."""
        if self.is_idle:
            self._exit_idle()
        else:
            self._enter_idle()

    def _enter_idle(self):
        # Stop any running countdown
        self.is_running = False
        self.is_paused  = False
        self.tick_timer.stop()
        self.pulse_timer.stop()
        self._set_expanded_style()

        # Switch to idle state
        self.is_idle = True
        self.idle_elapsed = 0

        # Visual: amber ring, update buttons
        self.timer_ring.set_ring_colors(C.AMBER, C.GOLD, C.AMBER, glow=C.AMBER)
        self.idle_btn.set_state("BACK", bg=C.AMBER)
        self.start_btn.set_state("IDLE", bg=C.SURFACE)
        self.msg_label.setText("Taking a break…")

        # Start counting up
        self.idle_timer.start()
        self._update_idle_display()

    def _exit_idle(self):
        self.idle_timer.stop()
        self.is_idle = False

        # Calculate how long they were away
        idle_mins = self.idle_elapsed // 60
        idle_secs = self.idle_elapsed % 60
        missed = self.idle_elapsed // TIMER_SECONDS  # how many 10-min cycles they missed

        # Restore normal ring colors
        self.timer_ring.set_ring_colors(C.RING_START, C.RING_MID, C.RING_END)
        self.idle_btn.set_state("IDLE", bg=C.SURFACE)

        # Show how long they were idle
        if idle_mins > 0:
            away_str = f"Away for {idle_mins}m {idle_secs}s"
        else:
            away_str = f"Away for {idle_secs}s"
        if missed > 0:
            away_str += f" — {missed} search{'es' if missed != 1 else ''} to catch up!"
        self.msg_label.setText(away_str)

        # Reset countdown and get ready
        self.idle_elapsed = 0
        self.remaining = TIMER_SECONDS
        self.start_btn.set_state("START", bg=C.ACCENT_DIM)
        self._update_display()

    def _idle_tick(self):
        """Count up every second while idle."""
        self.idle_elapsed += 1
        self._update_idle_display()
        if self.is_mini:
            self._update_mini_idle()

    def _update_idle_display(self):
        """Show elapsed idle time counting up, with amber ring filling over 10-min cycles."""
        mins = self.idle_elapsed // 60
        secs = self.idle_elapsed % 60
        time_str = f"{mins:02d}:{secs:02d}"
        # Ring fills up over each 10-min cycle (resets visually each cycle)
        progress = (self.idle_elapsed % TIMER_SECONDS) / TIMER_SECONDS
        self.timer_ring.set_progress(progress, time_str)

    def _update_mini_idle(self):
        """Mini ring display during idle."""
        mins = self.idle_elapsed // 60
        txt = f"{mins}m" if mins > 0 else f"{self.idle_elapsed}s"
        progress = (self.idle_elapsed % TIMER_SECONDS) / TIMER_SECONDS
        self.mini_ring.set_state(progress, txt)

    def _tick(self):
        self.remaining -= 1
        if self.remaining <= 0:
            self.remaining = 0
            self.is_running = False
            self.tick_timer.stop()
            self._on_complete()
        self._update_display()
        if self.is_mini:
            self._update_mini()

    def _on_complete(self):
        self.streak += 1
        self.start_btn.set_state("GO AGAIN", bg=C.ACCENT_DIM)

        self.msg_index = (self.msg_index + 1) % len(MESSAGES)
        self.msg_label.setText(MESSAGES[self.msg_index])

        if self.is_mini:
            self._expand()

        self.pulse_timer.start()
        self._notify()
        self._play_sound()

    # ─── DISPLAY ────────────────────────────────────────────────────────

    def _update_display(self):
        progress = self.remaining / TIMER_SECONDS
        mins = self.remaining // 60
        secs = self.remaining % 60
        time_str = f"{mins:02d}:{secs:02d}"

        self.timer_ring.set_progress(progress, time_str)

    def _pulse(self):
        self._pulse_on = not self._pulse_on
        if self._pulse_on:
            self._set_expanded_style(f"rgba({C.ROSE.red()},{C.ROSE.green()},{C.ROSE.blue()},80)")
        else:
            self._set_expanded_style()

    # ─── NOTIFICATIONS & SOUND ──────────────────────────────────────────

    def _notify(self):
        try:
            subprocess.Popen([
                "osascript", "-e",
                f'display notification "10 minutes are up! Go check for new postings. '
                f'(Search #{self.streak} today)" '
                f'with title "⏰ Job Search Timer" sound name "Glass"'
            ])
        except Exception:
            pass

    def _play_sound(self):
        try:
            subprocess.Popen(["afplay", "/System/Library/Sounds/Glass.aiff"])
        except Exception:
            pass


# ─── macOS: hide from Dock without Qt.Tool ──────────────────────────────────
def _hide_from_dock():
    """Set NSApplicationActivationPolicyAccessory so the app hides from
    Dock and Cmd+Tab, but the window stays visible when other apps are active."""
    try:
        objc = ctypes.cdll.LoadLibrary(ctypes.util.find_library('objc'))
        objc.objc_getClass.restype = ctypes.c_void_p
        objc.sel_registerName.restype = ctypes.c_void_p
        objc.objc_msgSend.restype = ctypes.c_void_p
        objc.objc_msgSend.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        NSApp = objc.objc_msgSend(
            objc.objc_getClass(b'NSApplication'),
            objc.sel_registerName(b'sharedApplication')
        )
        # NSApplicationActivationPolicyAccessory = 1
        objc.objc_msgSend.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_long]
        objc.objc_msgSend(NSApp, objc.sel_registerName(b'setActivationPolicy:'), 1)
    except Exception:
        pass


# ─── ENTRY ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("Job Search Timer")

    from PyQt5.QtGui import QPalette
    palette = QPalette()
    palette.setColor(QPalette.Window, C.BG)
    palette.setColor(QPalette.WindowText, C.FG)
    app.setPalette(palette)

    widget = JobTimerWidget()
    sys.exit(app.exec_())
