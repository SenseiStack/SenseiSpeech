"""Type text into active window - cross-platform."""

import platform
import time
from dataclasses import dataclass
from typing import Optional


@dataclass
class TypeResult:
    """Result of typing operation."""
    success: bool
    chars_typed: int
    target_window: str
    error: Optional[str] = None


class TextTyper:
    """Types text into the active window.

    Features:
    - Cross-platform (Windows, macOS, Linux)
    - Clipboard-based for speed and Unicode support
    - Fallback to key-by-key typing
    - Preserves original clipboard content
    """

    def __init__(
        self,
        use_clipboard: bool = True,
        typing_delay: float = 0.0,
    ):
        """Initialize typer.

        Args:
            use_clipboard: Use clipboard for fast typing (recommended).
            typing_delay: Delay between keystrokes if not using clipboard.
        """
        self.use_clipboard = use_clipboard
        self.typing_delay = typing_delay
        self._system = platform.system()

    def type_text(self, text: str) -> TypeResult:
        """Type text into the active window.

        Args:
            text: Text to type.

        Returns:
            TypeResult with success status and metadata.
        """
        if not text:
            return TypeResult(
                success=True,
                chars_typed=0,
                target_window="",
            )

        try:
            window_title = self._get_active_window_title()

            if self.use_clipboard:
                self._type_via_clipboard(text)
            else:
                self._type_directly(text)

            return TypeResult(
                success=True,
                chars_typed=len(text),
                target_window=window_title,
            )

        except Exception as e:
            return TypeResult(
                success=False,
                chars_typed=0,
                target_window="",
                error=str(e),
            )

    def _type_via_clipboard(self, text: str) -> None:
        """Type using clipboard (fast, supports Unicode)."""
        import pyperclip
        import pyautogui

        # Save original clipboard
        try:
            original = pyperclip.paste()
        except Exception:
            original = ""

        try:
            # Copy text to clipboard
            pyperclip.copy(text)

            # Small delay for clipboard sync
            time.sleep(0.05)

            # Paste (Ctrl+V on Windows/Linux, Cmd+V on macOS)
            if self._system == "Darwin":
                pyautogui.hotkey("command", "v")
            else:
                pyautogui.hotkey("ctrl", "v")

            # Small delay for paste to complete
            time.sleep(0.05)

        finally:
            # Restore original clipboard
            try:
                pyperclip.copy(original)
            except Exception:
                pass

    def _type_directly(self, text: str) -> None:
        """Type key-by-key (slower but more compatible)."""
        import pyautogui

        # Disable pyautogui's built-in pause
        pyautogui.PAUSE = self.typing_delay

        for char in text:
            pyautogui.write(char, interval=self.typing_delay)

    def _get_active_window_title(self) -> str:
        """Get the title of the active window."""
        try:
            if self._system == "Windows":
                import ctypes
                from ctypes import wintypes

                user32 = ctypes.windll.user32
                hwnd = user32.GetForegroundWindow()

                length = user32.GetWindowTextLengthW(hwnd) + 1
                buffer = ctypes.create_unicode_buffer(length)
                user32.GetWindowTextW(hwnd, buffer, length)

                return buffer.value

            elif self._system == "Darwin":
                # macOS - use AppKit
                try:
                    from AppKit import NSWorkspace
                    active_app = NSWorkspace.sharedWorkspace().activeApplication()
                    return active_app.get("NSApplicationName", "Unknown")
                except ImportError:
                    return "Unknown (install pyobjc)"

            else:
                # Linux - try xdotool
                import subprocess
                result = subprocess.run(
                    ["xdotool", "getactivewindow", "getwindowname"],
                    capture_output=True,
                    text=True,
                )
                return result.stdout.strip() if result.returncode == 0 else "Unknown"

        except Exception:
            return "Unknown"
