"""Text-to-Speech engine for local speech synthesis."""

import pyttsx3
import threading
import queue
from typing import Optional


class TTSEngine:
    """Local, privacy-first Text-to-Speech engine using SAPI5 (Windows).
    
    Features:
    - 100% offline
    - Thread-safe queue-based processing
    - Adjustable rate and volume
    """

    def __init__(self, rate: int = 200, volume: float = 1.0, on_complete=None):
        self._rate = rate
        self._volume = volume
        self._voice_id = None
        self._on_complete = on_complete
        self._queue = queue.Queue()
        self._stop_event = threading.Event()
        self._skip_event = threading.Event() # For stopping mid-sentence
        self._worker_thread = None
        self._jitter_enabled = True # Enabled by default for naturalness

    def start(self):
        """Start the TTS worker thread."""
        if self._worker_thread and self._worker_thread.is_alive():
            return
        
        self._stop_event.clear()
        self._skip_event.clear()
        self._worker_thread = threading.Thread(target=self._worker, daemon=True)
        self._worker_thread.start()

    def stop(self):
        """Immediately stop all speech and clear queue."""
        self._skip_event.set()
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
                self._queue.task_done()
            except queue.Empty:
                break
        
        # Stop current utterance if possible (pyttsx3 stop is usually enough but needs thread context)
        # Note: We rely on the worker loop checking _skip_event before the next chunk.

    def get_available_voices(self):
        """Return list of available system voices."""
        # Need a temporary engine to query
        temp_engine = pyttsx3.init()
        voices = temp_engine.getProperty('voices')
        return [{"id": v.id, "name": v.name} for v in voices]

    def set_voice(self, voice_id: str):
        """Set the engine voice ID."""
        self._voice_id = voice_id

    def speak(self, text: str):
        """Enqueue text for speech synthesis."""
        if not text:
            return
        self._skip_event.clear()
        self._queue.put(text)

    def _worker(self):
        """Worker thread for serial processing of speech requests."""
        import random # For internal jitter if processor isn't used
        engine = pyttsx3.init()
        
        def _on_end(name, completed):
            if self._on_complete:
                self._on_complete()

        engine.connect('finished-utterance', _on_end)

        while not self._stop_event.is_set():
            try:
                text = self._queue.get(timeout=1.0)
                if text is None:  # Stop signal
                    break
                
                if self._skip_event.is_set():
                    self._queue.task_done()
                    continue

                # Set voice
                if self._voice_id:
                    try:
                        engine.setProperty('voice', self._voice_id)
                    except:
                        pass # Handle invalid voice IDs

                # Apply Prosody Jitter (Naturalness)
                current_rate = self._rate
                current_vol = self._volume
                
                if self._jitter_enabled:
                    # Randomize ±4%
                    current_rate = int(self._rate * random.uniform(0.96, 1.04))
                    current_vol = max(0.1, min(1.0, self._volume * random.uniform(0.97, 1.03)))

                engine.setProperty('rate', current_rate)
                engine.setProperty('volume', current_vol)
                
                engine.say(text)
                engine.runAndWait()
                
                self._queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                print(f"TTS Error: {e}")
                continue
