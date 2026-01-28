"""UI Components - Floating button and system tray."""

import os
from pathlib import Path

from PyQt6.QtWidgets import (
    QApplication,
    QWidget,
    QPushButton,
    QSystemTrayIcon,
    QMenu,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QDialog,
    QFormLayout,
    QComboBox,
    QLineEdit,
    QCheckBox,
    QDialogButtonBox,
    QGroupBox,
    QListWidget,
    QListWidgetItem,
    QSplitter,
    QTextEdit,
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QPropertyAnimation, QEasingCurve, QSize
from PyQt6.QtGui import QIcon, QAction, QCursor, QFont, QPainter, QColor, QPen

# Get assets directory
ASSETS_DIR = Path(__file__).parent.parent / "assets"


def get_icon() -> QIcon:
    """Get the JOATMOB icon."""
    icon_path = ASSETS_DIR / "icon.svg"
    if icon_path.exists():
        return QIcon(str(icon_path))
    # Fallback to empty icon
    return QIcon()


class FloatingButton(QWidget):
    """Floating microphone button - Wispr Flow style.

    Features:
    - Always on top
    - Draggable
    - Visual states: idle, recording, processing
    - Smooth animations
    """

    clicked = pyqtSignal()

    # Colors
    COLOR_IDLE = "#4CAF50"       # Green
    COLOR_RECORDING = "#f44336"  # Red
    COLOR_PROCESSING = "#FF9800" # Orange
    COLOR_HOVER_IDLE = "#45a049"
    COLOR_HOVER_RECORDING = "#da190b"

    def __init__(self, size: int = 56):
        super().__init__()

        self.button_size = size
        self._state = "idle"  # idle, recording, processing
        self._drag_position = None

        self._setup_window()
        self._setup_button()
        self._position_on_screen()

    def _setup_window(self):
        """Configure window properties."""
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(self.button_size + 10, self.button_size + 10)

    def _setup_button(self):
        """Create the button."""
        self.button = QPushButton(self)
        self.button.setFixedSize(self.button_size, self.button_size)
        self.button.move(5, 5)
        self.button.clicked.connect(self.clicked.emit)
        self.button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        # Make button draggable
        self.button.mousePressEvent = self._button_mouse_press
        self.button.mouseMoveEvent = self._button_mouse_move

        self._update_style()

    def _position_on_screen(self):
        """Position button on right side of screen."""
        screen = QApplication.primaryScreen().geometry()
        x = screen.width() - self.button_size - 30
        y = screen.height() // 2 - self.button_size // 2
        self.move(x, y)

    def _update_style(self):
        """Update button appearance based on state."""
        if self._state == "recording":
            bg_color = self.COLOR_RECORDING
            hover_color = self.COLOR_HOVER_RECORDING
            text = "●"
            use_icon = False
        elif self._state == "processing":
            bg_color = self.COLOR_PROCESSING
            hover_color = self.COLOR_PROCESSING
            text = "..."
            use_icon = False
        else:
            bg_color = self.COLOR_IDLE
            hover_color = self.COLOR_HOVER_IDLE
            text = ""
            use_icon = True

        self.button.setStyleSheet(f"""
            QPushButton {{
                background-color: {bg_color};
                color: white;
                border: none;
                border-radius: {self.button_size // 2}px;
                font-size: 20px;
            }}
            QPushButton:hover {{
                background-color: {hover_color};
            }}
        """)

        if use_icon:
            icon = get_icon()
            self.button.setIcon(icon)
            self.button.setIconSize(QSize(self.button_size - 16, self.button_size - 16))
            self.button.setText("")
        else:
            self.button.setIcon(QIcon())
            self.button.setText(text)

    def _button_mouse_press(self, event):
        """Handle mouse press for dragging."""
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def _button_mouse_move(self, event):
        """Handle mouse move for dragging."""
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_position:
            new_pos = event.globalPosition().toPoint() - self._drag_position
            self.move(new_pos)
            event.accept()

    # Public methods

    def set_idle(self):
        """Set to idle state (green)."""
        self._state = "idle"
        self._update_style()

    def set_recording(self):
        """Set to recording state (red)."""
        self._state = "recording"
        self._update_style()

    def set_processing(self):
        """Set to processing state (orange)."""
        self._state = "processing"
        self._update_style()


class SystemTray(QSystemTrayIcon):
    """System tray icon with menu.

    Features:
    - Status indication
    - Quick access menu
    - Search Archive (#31)
    - Quit option
    """

    quit_requested = pyqtSignal()
    settings_requested = pyqtSignal()
    search_requested = pyqtSignal()
    speak_requested = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)

        # Set the JOATMOB icon
        self.setIcon(get_icon())

        self._setup_menu()
        self.setToolTip("SenseiSpeech\nClick floating button or Ctrl+Shift+Space")
        self.show()

    def _setup_menu(self):
        """Create tray menu."""
        menu = QMenu()

        # Status (non-clickable)
        self.status_action = QAction("Ready", menu)
        self.status_action.setEnabled(False)
        menu.addAction(self.status_action)

        menu.addSeparator()

        # Search Archive (#31)
        search_action = QAction("Search Archive...", menu)
        search_action.triggered.connect(self.search_requested.emit)
        menu.addAction(search_action)

        # Settings
        settings_action = QAction("Settings...", menu)
        settings_action.triggered.connect(self.settings_requested.emit)
        menu.addAction(settings_action)

        menu.addSeparator()

        # Quit
        quit_action = QAction("Quit", menu)
        quit_action.triggered.connect(self.quit_requested.emit)
        menu.addAction(quit_action)

        self.setContextMenu(menu)

    def set_status(self, status: str):
        """Update status text."""
        self.status_action.setText(status)
        self.setToolTip(f"SenseiSpeech - {status}")


class ToastNotification(QWidget):
    """Brief toast notification."""

    def __init__(self, message: str, duration: int = 2000):
        super().__init__()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool |
            Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)

        label = QLabel(message)
        label.setStyleSheet("""
            QLabel {
                background-color: rgba(50, 50, 50, 230);
                color: white;
                padding: 12px 20px;
                border-radius: 8px;
                font-size: 14px;
            }
        """)
        layout.addWidget(label)

        self.adjustSize()
        self._position()

        # Auto-hide
        QTimer.singleShot(duration, self.close)

    def _position(self):
        """Position at bottom center of screen."""
        screen = QApplication.primaryScreen().geometry()
        x = (screen.width() - self.width()) // 2
        y = screen.height() - self.height() - 100
        self.move(x, y)


class SettingsDialog(QDialog):
    """Settings dialog for SenseiSpeech."""

    def __init__(self, parent=None, current_model: str = "base.en", current_hotkey: str = "ctrl+shift+space", voices=None, current_voice=None):
        super().__init__(parent)
        self.setWindowTitle("SenseiSpeech Settings")
        self.setWindowIcon(get_icon())
        self.setMinimumWidth(400)
        
        self._current_model = current_model
        self._current_hotkey = current_hotkey
        self._voices = voices or []
        self._current_voice = current_voice
        
        self._setup_ui()
        
        # Populate voices
        for voice in self._voices:
            self.voice_combo.addItem(voice["name"], voice["id"])
            if voice["id"] == self._current_voice:
                self.voice_combo.setCurrentIndex(self.voice_combo.count() - 1)

    def _setup_ui(self):
        # Apply JOATMOB brand stylesheet
        self.setStyleSheet("""
            QDialog {
                background-color: #F4F3EE;
            }
            QLabel {
                color: #3D3B38;
                font-size: 13px;
            }
            QGroupBox {
                font-weight: bold;
                color: #3D3B38;
                border: 1px solid #A39E93;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
                color: #9A7066;
            }
            QComboBox, QLineEdit {
                background-color: white;
                color: #3D3B38;
                border: 1px solid #A39E93;
                border-radius: 4px;
                padding: 6px 10px;
                min-height: 20px;
            }
            QComboBox:focus, QLineEdit:focus {
                border: 2px solid #9A7066;
            }
            QCheckBox {
                color: #3D3B38;
                font-size: 13px;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border: 1px solid #A39E93;
                border-radius: 3px;
                background: white;
            }
            QCheckBox::indicator:checked {
                background-color: #9A7066;
                border: 1px solid #9A7066;
            }
            QComboBox::drop-down {
                border: none;
                padding-right: 10px;
            }
            QPushButton {
                background-color: #9A7066;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 20px;
                font-weight: bold;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #8A6056;
            }
        """)

        layout = QVBoxLayout(self)

        # Transcription settings
        transcription_group = QGroupBox("Transcription")
        transcription_layout = QFormLayout(transcription_group)

        self.model_combo = QComboBox()
        self.model_combo.addItems([
            "tiny.en - Fastest (39MB)",
            "base.en - Balanced (142MB)",
            "small.en - Better (466MB)",
            "medium.en - Best (1.5GB)",
        ])
        # Set current selection
        model_map = {"tiny.en": 0, "base.en": 1, "small.en": 2, "medium.en": 3}
        self.model_combo.setCurrentIndex(model_map.get(self._current_model, 1))
        transcription_layout.addRow("Whisper Model:", self.model_combo)

        layout.addWidget(transcription_group)

        # Hotkey settings
        hotkey_group = QGroupBox("Hotkey")
        hotkey_layout = QFormLayout(hotkey_group)

        self.hotkey_edit = QLineEdit(self._current_hotkey)
        self.hotkey_edit.setPlaceholderText("e.g., ctrl+shift+space")
        hotkey_layout.addRow("Global Hotkey:", self.hotkey_edit)

        layout.addWidget(hotkey_group)

        # Info
        info_label = QLabel(
            "Note: Changes require restart to take effect.\n"
            "Larger models are more accurate but slower."
        )
        info_label.setStyleSheet("color: #8A8579; font-size: 11px;")  # Warm Stone
        layout.addWidget(info_label)

        # System settings
        system_group = QGroupBox("System")
        system_layout = QVBoxLayout(system_group)
        self.autostart_check = QCheckBox("Start SenseiSpeech on login")
        self.tts_check = QCheckBox("Speak transcriptions (TTS)")
        
        # Voice selection
        voice_layout = QHBoxLayout()
        voice_label = QLabel("TTS Voice:")
        self.voice_combo = QComboBox()
        voice_layout.addWidget(voice_label)
        voice_layout.addWidget(self.voice_combo)
        
        system_layout.addWidget(self.autostart_check)
        system_layout.addWidget(self.tts_check)
        system_layout.addLayout(voice_layout)
        layout.addWidget(system_group)

        # Buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_settings(self) -> dict:
        """Get the current settings from the dialog."""
        model_index = self.model_combo.currentIndex()
        models = ["tiny.en", "base.en", "small.en", "medium.en"]
        voice_id = self.voice_combo.currentData()
        return {
            "model": models[model_index],
            "hotkey": self.hotkey_edit.text(),
            "autostart": self.autostart_check.isChecked(),
            "tts_enabled": self.tts_check.isChecked(),
            "tts_voice": voice_id
        }


class SearchArchiveDialog(QDialog):
    """Search Archive dialog for SenseiSpeech.

    Addresses Feature #31: Archive Search - allows users to search through
    their interaction logs (transcriptions) stored in the local archive.
    """

    speak_requested = pyqtSignal(str) 

    def __init__(self, logger, parent=None):
        """Initialize the search dialog.

        Args:
            logger: InteractionLogger instance with search capability
            parent: Parent widget
        """
        super().__init__(parent)
        self.logger = logger
        self.speak_signal = pyqtSignal(str) # For parent to connect
        self.setWindowTitle("Search Archive")
        self.setWindowIcon(get_icon()) # Branded logo
        self.setMinimumSize(700, 500)
        self._setup_ui()
        self._load_recent()

    def _setup_ui(self):
        """Set up the dialog UI."""
        # Apply JOATMOB brand stylesheet
        self.setStyleSheet("""
            QDialog {
                background-color: #F4F3EE;
            }
            QLabel {
                color: #3D3B38;
                font-size: 13px;
            }
            QLineEdit {
                background-color: white;
                color: #3D3B38;
                border: 1px solid #A39E93;
                border-radius: 4px;
                padding: 8px 12px;
                font-size: 14px;
            }
            QLineEdit:focus {
                border: 2px solid #9A7066;
            }
            QPushButton {
                background-color: #9A7066;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #8A6056;
            }
            QListWidget {
                background-color: white;
                color: #3D3B38;
                border: 1px solid #A39E93;
                border-radius: 4px;
                font-size: 13px;
            }
            QListWidget::item {
                padding: 8px;
                border-bottom: 1px solid #E8E6E1;
            }
            QListWidget::item:selected {
                background-color: #9A7066;
                color: white;
            }
            QListWidget::item:hover {
                background-color: #F0EDE8;
            }
            QTextEdit {
                background-color: white;
                color: #3D3B38;
                border: 1px solid #A39E93;
                border-radius: 4px;
                font-size: 13px;
                padding: 8px;
            }
        """)

        layout = QVBoxLayout(self)

        # Search bar
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search transcriptions...")
        self.search_input.returnPressed.connect(self._do_search)
        search_layout.addWidget(self.search_input)

        self.search_btn = QPushButton("Search")
        self.search_btn.clicked.connect(self._do_search)
        search_layout.addWidget(self.search_btn)

        layout.addLayout(search_layout)

        # Results splitter (list + detail)
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Results list
        self.results_list = QListWidget()
        self.results_list.itemClicked.connect(self._show_detail)
        splitter.addWidget(self.results_list)

        # Detail view
        self.detail_view = QTextEdit()
        self.detail_view.setReadOnly(True)
        splitter.addWidget(self.detail_view)

        splitter.setSizes([300, 400])
        layout.addWidget(splitter)

        # Status bar
        self.status_label = QLabel("Showing recent transcriptions")
        self.status_label.setStyleSheet("color: #8A8579; font-size: 11px;")
        layout.addWidget(self.status_label)

        # Buttons layout
        btn_layout = QHBoxLayout()
        
        self.speak_item_btn = QPushButton("Speak Entry")
        self.speak_item_btn.setEnabled(False)
        self.speak_item_btn.clicked.connect(self._on_speak_clicked)
        btn_layout.addWidget(self.speak_item_btn)

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.close)
        btn_layout.addWidget(close_btn)
        
        layout.addLayout(btn_layout)

    def _load_recent(self):
        """Load recent transcriptions on dialog open."""
        self.results_list.clear()
        self._results = self.logger.get_recent_logs(limit=30)
        self._populate_list(self._results)
        self.status_label.setText(f"Showing {len(self._results)} recent transcriptions")

    def _do_search(self):
        """Execute search."""
        query = self.search_input.text().strip()
        if not query:
            self._load_recent()
            return

        self.results_list.clear()
        self.detail_view.clear()
        self._results = self.logger.search(query, max_results=50)
        self._populate_list(self._results)
        self.status_label.setText(f"Found {len(self._results)} results for '{query}'")

    def _populate_list(self, results):
        """Populate the results list."""
        for entry in results:
            # Format: [TIME] Cleaned text preview...
            timestamp = entry.get("timestamp", "")
            time_part = timestamp.split("T")[1][:5] if "T" in timestamp else timestamp[:5]
            date_str = entry.get("_date", "")
            cleaned = entry.get("cleaned", entry.get("original", ""))
            preview = cleaned[:60] + "..." if len(cleaned) > 60 else cleaned

            item_text = f"[{date_str} {time_part}] {preview}"
            item = QListWidgetItem(item_text)
            item.setData(Qt.ItemDataRole.UserRole, entry)
            self.results_list.addItem(item)

    def _show_detail(self, item):
        """Show detail of selected item."""
        entry = item.data(Qt.ItemDataRole.UserRole)
        if not entry:
            return

        timestamp = entry.get("timestamp", "Unknown")
        original = entry.get("original", "")
        cleaned = entry.get("cleaned", "")
        app_focus = entry.get("app_focus", "Unknown")
        duration = entry.get("duration", 0)
        confidence = entry.get("confidence", 0)
        interaction_type = entry.get("type", "STT")

        detail = f"""<h3>Transcription Details</h3>
<p><b>Time:</b> {timestamp}</p>
<p><b>Type:</b> {interaction_type}</p>
<p><b>Application:</b> {app_focus}</p>
<p><b>Duration:</b> {duration:.1f}s</p>
<p><b>Confidence:</b> {confidence*100:.0f}%</p>

<h4>Original Text</h4>
<p style="background-color: #F0EDE8; padding: 10px; border-radius: 4px;">{original}</p>

<h4>Cleaned Text</h4>
<p style="background-color: #E8F5E9; padding: 10px; border-radius: 4px;">{cleaned}</p>
"""
        self.detail_view.setHtml(detail)
        self.speak_item_btn.setEnabled(True)

    def _on_speak_clicked(self):
        """Handle speak button click."""
        text = self.detail_view.toPlainText()
        # Extract just the cleaned text if possible, or use all text
        item = self.results_list.currentItem()
        if item:
            entry = item.data(Qt.ItemDataRole.UserRole)
            text_to_speak = entry.get("cleaned", entry.get("original", ""))
            # Emit signal for parent to handle
            self.speak_requested.emit(text_to_speak)
        else:
            self.speak_requested.emit(text)
