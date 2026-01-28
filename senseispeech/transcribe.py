"""Transcription using Whisper.cpp (premium local transcription)."""

import numpy as np
import os
from pathlib import Path
from dataclasses import dataclass
from typing import Optional
from pywhispercpp.model import Model


@dataclass
class TranscriptionResult:
    """Result of transcription."""
    text: str
    language: str
    confidence: float
    duration: float


class Transcriber:
    """Premium local transcription using Whisper.cpp.

    Features:
    - Same quality as OpenAI Whisper
    - Runs 100% locally (private)
    - Fast C++ implementation
    - Multiple model sizes
    - Works on Python 3.12+
    """

    # Model sizes: tiny, base, small, medium, large
    # English-only models: tiny.en, base.en, small.en, medium.en
    MODELS = ["tiny", "tiny.en", "base", "base.en", "small", "small.en", "medium", "medium.en", "large"]

    def __init__(
        self,
        model_size: str = "base.en",
        models_dir: Optional[Path] = None,
    ):
        """Initialize transcriber.

        Args:
            model_size: Model size (tiny, base, small, medium, large).
                        Add .en for English-only (faster).
            models_dir: Directory to store models. Defaults to ~/.senseispeech/models
        """
        self.model_size = model_size
        self.models_dir = models_dir or Path.home() / ".senseispeech" / "models"
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self._model: Optional[Model] = None

    def load(self) -> None:
        """Load the Whisper model."""
        if self._model is not None:
            return

        print(f"Loading Whisper model: {self.model_size}...")
        print(f"Models directory: {self.models_dir}")

        # pywhispercpp will auto-download the model
        self._model = Model(
            self.model_size,
            models_dir=str(self.models_dir),
            print_progress=True,
        )
        print("Whisper model ready!")

    def transcribe(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
        language: Optional[str] = "en",
        prompt: Optional[str] = None,
    ) -> TranscriptionResult:
        """Transcribe audio to text.

        Args:
            audio: Audio data as numpy array (float32, mono, 16kHz).
            sample_rate: Sample rate of audio.
            language: Language code or None for auto-detect.
            prompt: Optional "initial prompt" to guide Whisper (accents, vocabulary).

        Returns:
            TranscriptionResult with text and metadata.
        """
        if self._model is None:
            self.load()

        if len(audio) == 0:
            return TranscriptionResult(
                text="",
                language="en",
                confidence=0.0,
                duration=0.0,
            )

        duration = len(audio) / sample_rate

        # Ensure float32
        if audio.dtype != np.float32:
            audio = audio.astype(np.float32)

        # Normalize to [-1, 1]
        max_val = np.abs(audio).max()
        if max_val > 1.0:
            audio = audio / max_val

        # Resample to 16kHz if needed
        if sample_rate != 16000:
            from scipy import signal
            num_samples = int(len(audio) * 16000 / sample_rate)
            audio = signal.resample(audio, num_samples).astype(np.float32)

        # Transcribe
        segments = self._model.transcribe(
            audio, 
            language=language,
            initial_prompt=prompt
        )

        # Combine segments
        text = " ".join(seg.text for seg in segments).strip()

        return TranscriptionResult(
            text=text,
            language=language or "en",
            confidence=0.95,
            duration=duration,
        )

    @property
    def is_loaded(self) -> bool:
        return self._model is not None
