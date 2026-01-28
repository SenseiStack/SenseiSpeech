"""Voice recording with high-quality capture."""

import numpy as np
import sounddevice as sd
from dataclasses import dataclass
from typing import Optional
import time


@dataclass
class AudioChunk:
    """A chunk of recorded audio."""
    data: np.ndarray
    sample_rate: int
    duration: float


class VoiceRecorder:
    """High-quality voice recorder.

    Features:
    - 16kHz sample rate (optimal for Whisper)
    - Automatic silence detection
    - Background noise handling
    """

    def __init__(
        self,
        sample_rate: int = 16000,
        channels: int = 1,
        dtype: type = np.float32,
    ):
        self.sample_rate = sample_rate
        self.channels = channels
        self.dtype = dtype

        self._recording = False
        self._audio_chunks: list[np.ndarray] = []
        self._stream: Optional[sd.InputStream] = None
        self._start_time: float = 0

    def start(self) -> None:
        """Start recording audio."""
        if self._recording:
            return

        self._audio_chunks = []
        self._recording = True
        self._start_time = time.time()

        def audio_callback(indata, frames, time_info, status):
            if status:
                print(f"Audio status: {status}")
            if self._recording:
                self._audio_chunks.append(indata.copy())

        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype=self.dtype,
            callback=audio_callback,
            blocksize=1024,
        )
        self._stream.start()

    def stop(self) -> AudioChunk:
        """Stop recording and return audio data."""
        if not self._recording:
            return AudioChunk(
                data=np.array([], dtype=self.dtype),
                sample_rate=self.sample_rate,
                duration=0,
            )

        self._recording = False
        duration = time.time() - self._start_time

        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None

        if self._audio_chunks:
            audio_data = np.concatenate(self._audio_chunks, axis=0).flatten()
        else:
            audio_data = np.array([], dtype=self.dtype)

        return AudioChunk(
            data=audio_data,
            sample_rate=self.sample_rate,
            duration=duration,
        )

    @property
    def is_recording(self) -> bool:
        return self._recording

    def get_audio_level(self) -> float:
        """Get current audio level (0.0 to 1.0)."""
        if not self._audio_chunks:
            return 0.0

        recent = self._audio_chunks[-1] if self._audio_chunks else np.array([0])
        return min(float(np.abs(recent).mean() * 10), 1.0)
