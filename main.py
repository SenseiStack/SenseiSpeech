"""SenseiSpeech launcher."""
import sys
import os


class NullWriter:
    """Null writer that silently discards all output."""
    def write(self, *args, **kwargs):
        pass
    def flush(self, *args, **kwargs):
        pass
    def fileno(self):
        raise OSError("NullWriter has no file descriptor")


# Fix for windowed PyInstaller builds (no console = sys.stdout/stderr are None)
if sys.stdout is None:
    sys.stdout = NullWriter()
if sys.stderr is None:
    sys.stderr = NullWriter()

from senseispeech.main import main

if __name__ == "__main__":
    main()
