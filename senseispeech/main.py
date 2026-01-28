"""SenseiSpeech - Voice-to-text that rivals Wispr Flow.

Simple. Fast. Just works.

Click the floating button (or press Ctrl+Shift+Space), speak, click again.
Your speech is transcribed, cleaned up, and typed into the active window.
"""

import os
import sys
import threading
from typing import Optional
import time
import pyperclip
import pyautogui

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QObject, pyqtSignal, QTimer

import keyboard

from .voice import VoiceRecorder
from .transcribe import Transcriber
from .cleanup import TextCleaner, fix_contractions
from senseispeech.processor import SpeechPreprocessor
from .typer import TextTyper
from .ui import SystemTray, ToastNotification, SettingsDialog, SearchArchiveDialog
from .components.joatmob_button import JoatmobFloatingButton
from .persistence import JsonPersistence
from .archive import InteractionLogger
from .autostart import set_autostart, is_autostart_enabled
from .tts import TTSEngine


class SignalBridge(QObject):
    """Thread-safe signal bridge for Qt."""
    transcription_done = pyqtSignal(str, float)  # text, duration
    error_occurred = pyqtSignal(str)
    speak_text = pyqtSignal(str)
    speak_finished = pyqtSignal()


class SenseiSpeech:
    """Main application.

    Features matching Wispr Flow:
    - Floating mic button
    - Global hotkey (Ctrl+Shift+Space)
    - High-quality transcription
    - Automatic cleanup (fillers, corrections)
    - Types into any active window
    """

    HOTKEY = "ctrl+shift+space"
    LISTEN_HOTKEY = "ctrl+shift+l"

    def __init__(self):
        # Qt app
        self.app = QApplication(sys.argv)
        self.app.setApplicationName("SenseiSpeech")
        self.app.setQuitOnLastWindowClosed(False)

        # Components
        self.settings = JsonPersistence("user_data/settings.json")
        self.logger = InteractionLogger(self.settings.get("log_dir", "user_data/logs"))
        self.processor = SpeechPreprocessor()
        
        self.recorder = VoiceRecorder()
        self.transcriber = Transcriber(model_size=self.settings.get("model_size", "base.en"))
        self.cleaner = TextCleaner()
        self.typer = TextTyper(use_clipboard=True)

        # Signals
        self.signals = SignalBridge()
        self.signals.transcription_done.connect(self._on_transcription_done)
        self.signals.error_occurred.connect(self._on_error)
        self.signals.speak_text.connect(self._speak)
        self.signals.speak_finished.connect(self._on_speak_finished)

        self.tts = TTSEngine(
            on_complete=self.signals.speak_finished.emit
        )
        self.tts.start()

        # State
        self._is_recording = False
        self._processing = False

        # UI
        self._setup_ui()
        self._setup_hotkey()

        # Amplitude Sync Timer
        self._amplitude_timer = QTimer()
        self._amplitude_timer.timeout.connect(self._update_amplitude)

        # Load model in background
        self._load_model_async()

    def _setup_ui(self):
        """Initialize UI components."""
        # Floating button (JOATMOB style) with position persistence
        self.button = JoatmobFloatingButton(persistence=self.settings)
        self.button.clicked.connect(self._toggle_recording)
        self.button.listen_clicked.connect(self._smart_read)
        self.button.stop_clicked.connect(self.tts.stop)
        
        # Audio status sync
        self.tts.set_voice(self.settings.get("tts_voice"))
        self.button.show()

        # System tray
        self.tray = SystemTray()
        self.tray.quit_requested.connect(self._quit)
        self.tray.settings_requested.connect(self._show_settings)
        self.tray.search_requested.connect(self._show_search)
        self.tray.set_status("Loading model...")

    def _setup_hotkey(self):
        """Register global hotkey."""
        try:
            # Register STT hotkey
            keyboard.add_hotkey(self.HOTKEY, self._toggle_recording)
            
            # Register Smart Read hotkey
            keyboard.add_hotkey(self.LISTEN_HOTKEY, self._smart_read)
            print(f"Hotkeys registered: {self.HOTKEY}, {self.LISTEN_HOTKEY}", flush=True)
        except Exception as e:
            print(f"Could not register hotkeys: {e}", flush=True)

    def _load_model_async(self):
        """Load Whisper model in background."""
        def load():
            try:
                self.transcriber.load()
                self.tray.set_status("Ready")
                # Use Qt signal to show toast from main thread
                from PyQt6.QtCore import QTimer
                QTimer.singleShot(0, lambda: self._show_toast("✅ SenseiSpeech ready!", duration=2000))
                print("SenseiSpeech ready!", flush=True)
            except Exception as e:
                print(f"Model load error: {e}", flush=True)
                self.signals.error_occurred.emit(f"Model load failed: {e}")

        thread = threading.Thread(target=load, daemon=True)
        thread.start()

    def _on_hotkey(self):
        """Handle hotkey press."""
        # Use Qt's thread-safe mechanism
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(0, self._toggle_recording)

    def _toggle_recording(self):
        """Toggle recording state."""
        if self._processing:
            return  # Ignore during processing

        if self._is_recording:
            self._stop_recording()
        else:
            self._start_recording()

    def _start_recording(self):
        """Start voice recording."""
        try:
            self._is_recording = True
            self.button.set_recording(True)
            self.tray.set_status("Recording...")
            self.recorder.start()
            self._amplitude_timer.start(30)  # Smooth 30fps sync
            self._show_toast("🎤 Recording...", duration=1500)
            print("Recording... Click again or press hotkey to stop.", flush=True)
        except Exception as e:
            print(f"Recording start error: {e}", flush=True)
            import traceback
            traceback.print_exc()
            self._is_recording = False
            self.button.set_idle()
            self._show_toast(f"⚠️ Recording error: {e}", duration=3000)

    def _stop_recording(self):
        """Stop recording and process."""
        try:
            self._is_recording = False
            self._processing = True
            self.button.set_transcribing(True)
            self.tray.set_status("Transcribing...")
            self._show_toast("⏳ Transcribing...", duration=5000)
            self._amplitude_timer.stop()
            self.button.set_audio_level(0.0)
            
            # Capture active window BEFORE typing (during recording end)
            self._last_active_window = self.typer._get_active_window_title()

            # Get audio
            audio_chunk = self.recorder.stop()
            print(f"Recorded {audio_chunk.duration:.1f}s of audio.", flush=True)

            # Process in background thread
            def process():
                try:
                    # Transcribe
                    print("Transcribing...", flush=True)

                    # Accent Priming: User Dictionary (#5) + Learned from Logs (#6)
                    accent_prompt = self._get_accent_prompt()
                    if accent_prompt:
                        print(f"Using accent prompt: {accent_prompt[:100]}...", flush=True)

                    result = self.transcriber.transcribe(
                        audio_chunk.data,
                        audio_chunk.sample_rate,
                        prompt=accent_prompt
                    )
                    print(f"Transcription result: '{result.text}'", flush=True)

                    if result.text:
                        # Clean up
                        cleaned = self.cleaner.clean(result.text)
                        text = fix_contractions(cleaned.cleaned)
                        print(f"Cleaned text: '{text}'", flush=True)

                        # Log interaction
                        self.logger.log_interaction(
                            original=result.text,
                            cleaned=text,
                            duration=audio_chunk.duration,
                            app_focus=self._last_active_window,
                            confidence=result.confidence
                        )

                        self.signals.transcription_done.emit(text, audio_chunk.duration)
                    else:
                        self.signals.transcription_done.emit("", audio_chunk.duration)

                except Exception as e:
                    print(f"Transcription error: {e}", flush=True)
                    import traceback
                    traceback.print_exc()
                    self.signals.error_occurred.emit(str(e))

            thread = threading.Thread(target=process, daemon=True)
            thread.start()
        except Exception as e:
            print(f"Stop recording error: {e}", flush=True)
            import traceback
            traceback.print_exc()
            self._processing = False
            self.button.set_idle()

    def _get_user_dictionary(self) -> Optional[str]:
        """Read user_data/dictionary.txt and return as a prompt string."""
        path = "user_data/dictionary.txt"
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    words = [line.strip() for line in f if line.strip()]
                    return ", ".join(words) if words else None
            except Exception:
                return None
        return None

    def _get_accent_prompt(self) -> Optional[str]:
        """Build the full accent priming prompt for Whisper.

        This combines:
        1. User dictionary (user_data/dictionary.txt) - explicit user vocabulary
        2. Learned vocabulary from logs (Feature #6) - automatically extracted

        Returns:
            Combined prompt string for Whisper's initial_prompt, or None if no data
        """
        prompts = []

        # 1. User dictionary (Feature #5)
        user_dict = self._get_user_dictionary()
        if user_dict:
            prompts.append(user_dict)

        # 2. Learned vocabulary from logs (Feature #6)
        learned_vocab = self.logger.get_learned_prompt(max_words=30)
        if learned_vocab:
            prompts.append(learned_vocab)

        if prompts:
            return ", ".join(prompts)
        return None

    def _update_amplitude(self):
        """Poll the recorder for current audio level and update UI."""
        if self._is_recording:
            level = self.recorder.get_audio_level()
            self.button.set_audio_level(level)

    def _on_transcription_done(self, text: str, duration: float):
        """Handle completed transcription."""
        try:
            print(f"_on_transcription_done called with: '{text}'", flush=True)
            self._processing = False
            self.button.set_idle()

            if not text:
                self.tray.set_status("No speech detected")
                self._show_toast("🔇 No speech detected", duration=2000)
                print("No speech detected.", flush=True)
                return

            # Type into active window
            print(f"Typing text: '{text}'", flush=True)
            result = self.typer.type_text(text)

            if result.success:
                status = f"Typed {result.chars_typed} chars"
                self.tray.set_status(status)
                # Show preview of transcribed text (truncate if long)
                preview = text[:50] + "..." if len(text) > 50 else text
                self._show_toast(f"✅ {preview}", duration=2500)
                print(f"{status} -> {result.target_window}", flush=True)
                print(f"Text: {text}", flush=True)

                if self.settings.get("tts_enabled", False):
                    self.signals.speak_text.emit(text)
            else:
                self.tray.set_status(f"Error: {result.error}")
                self._show_toast(f"⚠️ Typing error: {result.error}", duration=3000)
                print(f"Typing error: {result.error}", flush=True)
        except Exception as e:
            print(f"Transcription done handler error: {e}", flush=True)
            import traceback
            traceback.print_exc()
            self._processing = False
            self.button.set_idle()
            self._show_toast(f"❌ Error: {e}", duration=3000)

    def _on_error(self, error: str):
        """Handle errors."""
        self._processing = False
        self.button.set_idle()
        self.tray.set_status(f"Error: {error}")
        self._show_toast(f"❌ Error: {error}", duration=3000)
        print(f"Error: {error}")

    def _show_toast(self, message: str, duration: int = 2000):
        """Show a toast notification. Cleans up previous toast before showing new one."""
        # Close any existing toast
        if hasattr(self, '_current_toast') and self._current_toast:
            try:
                self._current_toast.close()
            except Exception:
                pass

        # Create and show new toast
        self._current_toast = ToastNotification(message, duration)
        self._current_toast.show()

    def _show_settings(self):
        """Show settings dialog."""
        voices = self.tts.get_available_voices()
        dialog = SettingsDialog(
            parent=None,
            current_model=self.settings.get("model", "base.en"),
            current_hotkey=self.settings.get("hotkey", "ctrl+shift+space"),
            voices=voices,
            current_voice=self.settings.get("tts_voice")
        )
        # Set current autostart/tts state
        dialog.autostart_check.setChecked(is_autostart_enabled())
        dialog.tts_check.setChecked(self.settings.get("tts_enabled", False))
        
        if dialog.exec():
            settings = dialog.get_settings()
            print(f"Settings changed: {settings}", flush=True)
            
            # Persist settings
            self.settings.set("model", settings.get("model")) # Changed from model_size
            self.settings.set("hotkey", settings.get("hotkey"))
            self.settings.set("tts_enabled", settings.get("tts_enabled", False))
            self.settings.set("tts_voice", settings.get("tts_voice")) # New setting
            
            # #9 Autostart Toggle
            autostart_enabled = settings.get("autostart", False)
            set_autostart(autostart_enabled)
            
            # Note: Would need app restart to apply model change
            self.tray.set_status("Restart to apply changes")

    def _show_search(self):
        """Show search archive dialog. Feature #31."""
        dialog = SearchArchiveDialog(self.logger)
        dialog.speak_requested.connect(self._speak)
        dialog.exec()

    def _speak(self, text: str):
        """Speak text using TTS engine with normalization and chunking."""
        if not text:
            return
            
        normalized = self.processor.normalize(text)
        chunks = self.processor.chunk(normalized)
        
        if chunks:
            if self.button:
                self.button.set_speaking(True)
            for chunk in chunks:
                self.tts.speak(chunk)

    def _on_speak_finished(self):
        """Reset button speaking state."""
        if self.button:
            self.button.set_speaking(False)

    def _smart_read(self):
        """Read selected text or clipboard with robust capture and normalization."""
        # 1. Robust Capture
        old_clipboard = pyperclip.paste()
        pyperclip.copy("") # Clear to detect change
        
        time.sleep(0.1)
        pyautogui.hotkey('ctrl', 'c')
        
        captured = ""
        # Wait up to 500ms for content
        for _ in range(5):
            time.sleep(0.1)
            captured = pyperclip.paste()
            if captured:
                break
        
        if not captured:
            # Fallback to whatever was there before if we failed to copy new
            captured = old_clipboard
            if not captured:
                self._show_toast("⚠️ No text selected to read", duration=2000)
                return

        # 2. Trigger Speak
        preview = (captured[:30] + "...") if len(captured) > 30 else captured
        self._show_toast(f"🔊 Reading: {preview}", duration=2000)
        self.signals.speak_text.emit(captured)

    def _quit(self):
        """Quit application."""
        try:
            self.tts.stop()
            keyboard.unhook_all()
        except Exception:
            pass
        self.app.quit()

    def run(self) -> int:
        """Run the application."""
        return self.app.exec()


def main():
    """Entry point."""
    # Only enable faulthandler if we have a real stderr (not windowed exe)
    if sys.stderr is not None and hasattr(sys.stderr, 'fileno'):
        try:
            sys.stderr.fileno()  # Test if it's a real file
            import faulthandler
            faulthandler.enable()
        except (OSError, ValueError):
            pass  # No console, skip faulthandler

    print("Starting SenseiSpeech...", flush=True)
    print("=" * 40, flush=True)
    print("Click the floating button or press Ctrl+Shift+Space", flush=True)
    print("Speak, then click/press again to stop", flush=True)
    print("Your speech will be typed into the active window", flush=True)
    print("=" * 40, flush=True)

    try:
        app = SenseiSpeech()
        print("SenseiSpeech initialized, starting event loop...", flush=True)
        sys.exit(app.run())
    except Exception as e:
        import traceback
        print(f"CRASH: {e}", flush=True)
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
