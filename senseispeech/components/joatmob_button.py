"""JOATMOB Branded Floating Button - CANONICAL VERSION

DO NOT MODIFY THIS FILE - This is the golden reference implementation.

Created: 2026-01-10
Purpose: Reusable JOATMOB-branded floating button with state animations

States:
- IDLE: Terracotta circle with JOATMOB icon (two petals + nodes)
- RECORDING: Pulsing glow rings expanding outward
- TRANSCRIBING: Spinning arc around the icon

Brand Colors:
- Terracotta: #9A7066 (primary)
- Charcoal: #3D3B38
- Deep Charcoal: #2D2926
- Soft Stone: #A39E93
- Warm Linen: #F4F3EE

Usage:
    from src.ui.components.joatmob_button import JoatmobFloatingButton

    button = JoatmobFloatingButton()
    button.clicked.connect(my_handler)
    button.show()

    # State changes
    button.set_recording(True)   # Pulsing glow
    button.set_transcribing(True)  # Spinning arc
    button.set_idle()  # Back to static
"""

from typing import Optional

from PyQt6.QtWidgets import QWidget, QApplication
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QPainter, QColor, QCursor, QPainterPath


class JoatmobFloatingButton(QWidget):
    """JOATMOB-branded floating button with state animations.

    This is the CANONICAL implementation - do not modify.
    Copy this file if you need to make changes.
    """

    clicked = pyqtSignal()
    listen_clicked = pyqtSignal()
    stop_clicked = pyqtSignal()

    # JOATMOB Brand Colors
    TERRACOTTA = "#9A7066"
    CHARCOAL = "#3D3B38"
    DEEP_CHARCOAL = "#2D2926"
    SOFT_STONE = "#A39E93"
    WARM_LINEN = "#F4F3EE"

    # States
    STATE_IDLE = "idle"
    STATE_RECORDING = "recording"
    STATE_TRANSCRIBING = "transcribing"
    STATE_SPEAKING = "speaking"

    def __init__(self, parent=None, size: int = 64, persistence=None):
        """Initialize the button.

        Args:
            parent: Parent widget
            size: Button diameter in pixels (default 64)
            persistence: Optional JsonPersistence instance for saving position
        """
        super().__init__(parent)

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool |
            Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

        # State
        self._state = self.STATE_IDLE
        self._is_hovered = False
        self._speaker_hovered = False
        self._mic_hovered = False
        self._drag_pos = None
        self._anim_phase = 0
        self._audio_level = 0.0  # Real-time voice intensity (0.0 to 1.0)

        # Persistence for position saving
        self._persistence = persistence

        # Size
        self._size = size
        self._glow_margin = 40  # Increased to prevent clipping
        self.setFixedSize(self._size + self._glow_margin * 2, self._size + self._glow_margin * 2)

        # Position
        self._load_position()

        # Animation timer
        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._anim_tick)

        self.setMouseTracking(True)

    def _load_position(self):
        """Load saved position or use default (bottom-right)."""
        screen = QApplication.primaryScreen().geometry()
        default_x = screen.width() - 150  # More space from edge
        default_y = screen.height() - 180

        if self._persistence:
            saved_pos = self._persistence.get("button_position")
            if saved_pos and isinstance(saved_pos, dict):
                x = saved_pos.get("x", default_x)
                y = saved_pos.get("y", default_y)
                # Ensure the button stays on screen
                x = max(0, min(x, screen.width() - self.width()))
                y = max(0, min(y, screen.height() - self.height()))
                self.move(x, y)
                return

        self.move(default_x, default_y)

    def _save_position(self):
        """Save current button position to persistence."""
        if self._persistence:
            pos = self.pos()
            self._persistence.set("button_position", {"x": pos.x(), "y": pos.y()})

    def paintEvent(self, event):
        """Draw JOATMOB icon with state-based effects."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        cx = self.width() // 2
        cy = self.height() // 2
        size = self._size

        # === RECORDING STATE: Pulsing glow rings ===
        if self._state == self.STATE_RECORDING:
            for i in range(4):  # Increased to 4 rings for more density
                phase = (self._anim_phase + i * 15) % 60
                progress = phase / 60.0
                
                # Dynamic expansion based on audio level
                # Base expansion + extra from volume
                max_expansion = 30 + (self._audio_level * 25)
                ring_r = size // 2 + int(max_expansion * progress)
                
                # Exponential fade for more "tactile" feel
                alpha = int(210 * (1 - (progress ** 1.5)) * (0.5 + self._audio_level * 0.5))

                painter.setBrush(Qt.BrushStyle.NoBrush)
                pen = painter.pen()
                # Clay Sienna / Terracotta blend
                pen.setColor(QColor(184, 132, 122, alpha)) 
                pen.setWidth(int(3 + self._audio_level * 4)) # Thicker rings when loud
                painter.setPen(pen)
                painter.drawEllipse(cx - ring_r, cy - ring_r, ring_r * 2, ring_r * 2)

        # === SPEAKING STATE: Ochre wave pulse ===
        if self._state == self.STATE_SPEAKING:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            pen = painter.pen()
            # Raw Ochre: #B08968
            phase = self._anim_phase % 40
            progress = phase / 40.0
            alpha = int(180 * (1 - progress))
            pen.setColor(QColor(176, 137, 104, alpha))
            pen.setWidth(3)
            painter.setPen(pen)
            r_base = size // 2 + 5
            r_pulse = r_base + int(15 * progress)
            painter.drawEllipse(cx - r_pulse, cy - r_pulse, r_pulse * 2, r_pulse * 2)

        # === TRANSCRIBING STATE: Spinning arc ===
        if self._state == self.STATE_TRANSCRIBING:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            pen = painter.pen()
            pen.setColor(QColor(self.SOFT_STONE))
            pen.setWidth(4)
            painter.setPen(pen)
            arc_r = size // 2 + 8
            start_angle = self._anim_phase * 16 * 6  # Degrees * 16
            painter.drawArc(cx - arc_r, cy - arc_r, arc_r * 2, arc_r * 2, start_angle, 90 * 16)

        # === Draw main circle background ===
        if self._state == self.STATE_RECORDING:
            bg_color = QColor("#B8847A")  # Brighter terracotta when recording
        elif self._state == self.STATE_SPEAKING:
            bg_color = QColor("#B08968")  # Raw Ochre when speaking
        elif self._is_hovered:
            bg_color = QColor("#7D5D54")  # Darker on hover
        else:
            bg_color = QColor(self.TERRACOTTA)

        painter.setBrush(bg_color)
        painter.setPen(Qt.PenStyle.NoPen)
        r = size // 2
        painter.drawEllipse(cx - r, cy - r, size, size)

        # === Draw JOATMOB icon (two petals + nodes) ===
        icon_scale = size / 100.0  # Original SVG is 100x100

        # Offset to center in circle
        ox = cx - size // 2
        oy = cy - size // 2

        painter.setPen(QColor(self.CHARCOAL))
        painter.setBrush(QColor(self.WARM_LINEN))

        # Upper-left petal
        petal1 = QPainterPath()
        petal1.moveTo(ox + 50 * icon_scale, oy + 50 * icon_scale)
        petal1.cubicTo(
            ox + 50 * icon_scale, oy + 40 * icon_scale,
            ox + 42 * icon_scale, oy + 28 * icon_scale,
            ox + 30 * icon_scale, oy + 28 * icon_scale
        )
        petal1.cubicTo(
            ox + 18 * icon_scale, oy + 28 * icon_scale,
            ox + 14 * icon_scale, oy + 42 * icon_scale,
            ox + 18 * icon_scale, oy + 52 * icon_scale
        )
        petal1.cubicTo(
            ox + 22 * icon_scale, oy + 62 * icon_scale,
            ox + 36 * icon_scale, oy + 64 * icon_scale,
            ox + 50 * icon_scale, oy + 50 * icon_scale
        )
        painter.drawPath(petal1)

        # Lower-right petal
        petal2 = QPainterPath()
        petal2.moveTo(ox + 50 * icon_scale, oy + 50 * icon_scale)
        petal2.cubicTo(
            ox + 50 * icon_scale, oy + 60 * icon_scale,
            ox + 58 * icon_scale, oy + 72 * icon_scale,
            ox + 70 * icon_scale, oy + 72 * icon_scale
        )
        petal2.cubicTo(
            ox + 82 * icon_scale, oy + 72 * icon_scale,
            ox + 86 * icon_scale, oy + 58 * icon_scale,
            ox + 82 * icon_scale, oy + 48 * icon_scale
        )
        petal2.cubicTo(
            ox + 78 * icon_scale, oy + 38 * icon_scale,
            ox + 64 * icon_scale, oy + 36 * icon_scale,
            ox + 50 * icon_scale, oy + 50 * icon_scale
        )
        painter.drawPath(petal2)

        # Corner nodes
        node_r = 4 * icon_scale
        painter.drawEllipse(int(ox + 16 * icon_scale - node_r), int(oy + 84 * icon_scale - node_r),
                           int(node_r * 2), int(node_r * 2))
        painter.drawEllipse(int(ox + 84 * icon_scale - node_r), int(oy + 16 * icon_scale - node_r),
                           int(node_r * 2), int(node_r * 2))

        # === Draw Speaker icon overlay if hovered ===
        if self._is_hovered:
            self._draw_speaker_overlay(painter, cx, cy, size)
            self._draw_mic_overlay(painter, cx, cy, size)

    def _draw_speaker_overlay(self, painter, cx, cy, size):
        """Draw small speaker icon at the top right of the button."""
        # Main circle r = size // 2
        # Center of speaker icon (shifted top-right)
        scx = cx + size // 2 - 8
        scy = cy - size // 2 + 8
        sr = 12
        
        # Background for speaker icon
        painter.setBrush(QColor("#3D3B38")) # Charcoal
        if self._speaker_hovered:
            # Shift to Raw Ochre tint when hovered
            painter.setBrush(QColor("#504D49"))
             
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(scx - sr, scy - sr, sr * 2, sr * 2)
        
        # Small decorative ring if hovered
        if self._speaker_hovered:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QColor("#B08968")) # Raw Ochre
            painter.drawEllipse(scx - sr - 2, scy - sr - 2, sr * 2 + 4, sr*2 + 4)

        # Speaker icon (path)
        painter.setPen(QColor(self.SOFT_STONE))
        painter.setBrush(QColor(self.SOFT_STONE))
        
        # Simple speaker cone
        scale = sr / 12.0
        path = QPainterPath()
        path.moveTo(scx - 4 * scale, scy - 3 * scale)
        path.lineTo(scx, scy - 3 * scale)
        path.lineTo(scx + 4 * scale, scy - 6 * scale)
        path.lineTo(scx + 4 * scale, scy + 6 * scale)
        path.lineTo(scx, scy + 3 * scale)
        path.lineTo(scx - 4 * scale, scy + 3 * scale)
        path.closeSubpath()
        painter.drawPath(path)
        
        # Sound waves
        painter.setBrush(Qt.BrushStyle.NoBrush)
        pen = painter.pen()
        pen.setWidth(int(1.5 * scale))
        painter.setPen(pen)
        painter.drawArc(int(scx + 2 * scale), int(scy - 4 * scale), int(6 * scale), int(8 * scale), -45 * 16, 90 * 16)

    def _draw_mic_overlay(self, painter, cx, cy, size):
        """Draw small mic icon at the top left of the button."""
        # Center of mic icon (shifted top-left)
        mcx = cx - size // 2 + 8
        mcy = cy - size // 2 + 8
        mr = 12
        
        # Background for mic icon
        painter.setBrush(QColor("#3D3B38")) # Charcoal
        if self._mic_hovered:
            painter.setBrush(QColor("#504D49"))
             
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(mcx - mr, mcy - mr, mr * 2, mr * 2)
        
        # Small decorative ring if hovered
        if self._mic_hovered:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QColor(184, 132, 122)) # Terracotta tint
            painter.drawEllipse(mcx - mr - 2, mcy - mr - 2, mr * 2 + 4, mr*2 + 4)

        # Mic icon (path)
        painter.setPen(QColor(self.WARM_LINEN))
        painter.setBrush(QColor(self.WARM_LINEN))
        
        scale = mr / 12.0
        # Mic body
        painter.drawRoundedRect(int(mcx - 3 * scale), int(mcy - 6 * scale), int(6 * scale), int(10 * scale), int(3 * scale), int(3 * scale))
        
        # Mic stand/bottom
        painter.setBrush(Qt.BrushStyle.NoBrush)
        pen = painter.pen()
        pen.setWidth(int(1.5 * scale))
        painter.setPen(pen)
        painter.drawArc(int(mcx - 5 * scale), int(mcy - 2 * scale), int(10 * scale), int(8 * scale), 180 * 16, 180 * 16)
        painter.drawLine(int(mcx), int(mcy + 6 * scale), int(mcx), int(mcy + 8 * scale))
        painter.drawLine(int(mcx - 3 * scale), int(mcy + 8 * scale), int(mcx + 3 * scale), int(mcy + 8 * scale))

    def _is_on_speaker(self, pos):
        """Check if point is within the speaker overlay."""
        if not self._is_hovered:
            return False
            
        cx = self.width() // 2
        cy = self.height() // 2
        size = self._size
        scx = cx + size // 2 - 8
        scy = cy - size // 2 + 8
        sr = 12
        
        dist = ((pos.x() - scx)**2 + (pos.y() - scy)**2)**0.5
        return dist <= sr + 2

    def _is_on_mic(self, pos):
        """Check if point is within the mic overlay."""
        if not self._is_hovered:
            return False
            
        cx = self.width() // 2
        cy = self.height() // 2
        size = self._size
        mcx = cx - size // 2 + 8
        mcy = cy - size // 2 + 8
        mr = 12
        
        dist = ((pos.x() - mcx)**2 + (pos.y() - mcy)**2)**0.5
        return dist <= mr + 2

    def enterEvent(self, event):
        """Handle mouse enter - show hover state."""
        self._is_hovered = True
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.repaint()

    def leaveEvent(self, event):
        """Handle mouse leave - remove hover state."""
        self._is_hovered = False
        self._speaker_hovered = False
        self._mic_hovered = False
        self.setCursor(QCursor(Qt.CursorShape.ArrowCursor))
        self.repaint()

    def mousePressEvent(self, event):
        """Handle mouse press - start drag tracking."""
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, event):
        """Handle mouse move - drag the button."""
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)

        # Update speaker/mic hover state for color change
        on_speaker = self._is_on_speaker(event.pos())
        on_mic = self._is_on_mic(event.pos())
        
        needs_repaint = False
        if on_speaker != self._speaker_hovered:
            self._speaker_hovered = on_speaker
            needs_repaint = True
        if on_mic != self._mic_hovered:
            self._mic_hovered = on_mic
            needs_repaint = True
            
        if needs_repaint:
            self.repaint()

    def mouseReleaseEvent(self, event):
        """Handle mouse release - emit click or save position."""
        if event.button() == Qt.MouseButton.LeftButton:
            if self._drag_pos is not None:
                # Use global position for distance calculation to distinguish drag from click
                pos = event.globalPosition().toPoint()
                moved = (pos - self._drag_pos - self.pos()).manhattanLength()
                print(f"DEBUG: Button released. Moved: {moved}px. Local pos: {event.pos()}", flush=True)
                
                if moved < 15: # Increased threshold for easier clicking
                    # Check if click was on speaker or mic icon
                    on_speaker = self._is_on_speaker(event.pos())
                    on_mic = self._is_on_mic(event.pos())
                    print(f"DEBUG: Click check -> on_speaker: {on_speaker}, on_mic: {on_mic}", flush=True)
                    
                    if on_speaker:
                        if self._state == self.STATE_SPEAKING:
                            print("DEBUG: Emitting stop_clicked", flush=True)
                            self.stop_clicked.emit()
                        else:
                            print("DEBUG: Emitting listen_clicked", flush=True)
                            self.listen_clicked.emit()
                    elif on_mic:
                        if self._state == self.STATE_SPEAKING:
                            self.stop_clicked.emit()
                        else:
                            self.clicked.emit()
                    else:
                        # Fallback to main click
                        if self._state == self.STATE_SPEAKING:
                            self.stop_clicked.emit()
                        else:
                            self.clicked.emit()
                else:
                    self._save_position()
            self._drag_pos = None

    # === State Management ===

    def set_idle(self):
        """Set to idle state (static icon)."""
        self._state = self.STATE_IDLE
        self._anim_timer.stop()
        self._anim_phase = 0
        self.repaint()

    def set_recording(self, is_recording: bool):
        """Set recording state with pulsing glow effect."""
        if is_recording:
            self._state = self.STATE_RECORDING
            self._anim_timer.start(30)  # Faster pulse (30ms per tick)
        else:
            self.set_idle()

    def set_transcribing(self, is_transcribing: bool):
        """Set transcribing state with spinning arc."""
        if is_transcribing:
            self._state = self.STATE_TRANSCRIBING
            self._anim_timer.start(30)  # Faster spin
        else:
            self.set_idle()

    def set_audio_level(self, level: float):
        """Update current audio level for sensory feedback.
        
        Args:
            level: Float between 0.0 and 1.0
        """
        self._audio_level = max(0.0, min(1.0, level))
        if self._state == self.STATE_RECORDING:
            self.repaint()

    def set_speaking(self, is_speaking: bool):
        """Set speaking state (playing TTS)."""
        if is_speaking:
            self._state = self.STATE_SPEAKING
            self._anim_timer.start(30)
        else:
            self.set_idle()

    def _anim_tick(self):
        """Animation frame update."""
        self._anim_phase += 1
        self.repaint()

    # === Visibility ===

    def set_visible_with_fade(self, visible: bool):
        """Show/hide the button."""
        if visible:
            self.show()
        else:
            self.hide()

    @property
    def state(self) -> str:
        """Get current state."""
        return self._state


# Alias for backward compatibility
FloatingVoiceButton = JoatmobFloatingButton
