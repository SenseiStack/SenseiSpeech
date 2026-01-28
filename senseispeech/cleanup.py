"""Text cleanup - Wispr Flow-style polish.

Transforms raw transcription into clean, polished text:
- Removes filler words (um, uh, like, you know)
- Handles corrections ("meet at 2, actually 3" → "meet at 3")
- Fixes punctuation
- Capitalizes properly
"""

import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class CleanupResult:
    """Result of text cleanup."""
    original: str
    cleaned: str
    changes_made: list[str]


class TextCleaner:
    """Cleans up voice transcription to polished text.

    Matches Wispr Flow's cleanup features:
    - Filler word removal
    - Real-time correction handling
    - Natural punctuation
    - Smart capitalization
    """

    # Filler words to remove
    FILLERS = [
        r"\bum+\b",
        r"\buh+\b",
        r"\bah+\b",
        r"\ber+\b",
        r"\bhmm+\b",
        r"\bhuh\b",
        r"\byou know\b",
        r"\bi mean\b",
        r"\bkind of\b",
        r"\bsort of\b",
        r"\bbasically\b",
        r"\bliterally\b",
        r"\bhonestly\b",
        r"\bactually\b(?!\s+\d)",  # Keep "actually" before numbers (corrections)
        r"\bso+\b(?=\s*,)",  # "so," at start of thought
        r"\blike\b(?=\s*,)",  # "like," as filler
        r"\bright\b(?=\s*[,?])",  # "right," or "right?"
    ]

    # Correction patterns - user correcting themselves
    CORRECTIONS = [
        # "X, actually Y" → "Y"
        (r"(\d+)[,\s]+(?:no|actually|wait|I mean|sorry)\s+(\d+)", r"\2"),
        # "X, no Y" → "Y"
        (r"(\w+)[,\s]+(?:no|actually|wait)[,\s]+(\w+)(?=\s|$|[,.])", r"\2"),
        # "scratch that, Y" → "Y"
        (r"[^.]*(?:scratch that|never mind|forget that)[,.\s]+", ""),
        # "wait, Y" at start → "Y"
        (r"^(?:wait|no|actually)[,\s]+", ""),
    ]

    # Punctuation fixes
    PUNCTUATION_FIXES = [
        # Multiple spaces → single
        (r"\s+", " "),
        # Space before punctuation
        (r"\s+([.,!?;:])", r"\1"),
        # No space after punctuation
        (r"([.,!?;:])(\w)", r"\1 \2"),
        # Multiple punctuation
        (r"([.,!?])+", r"\1"),
        # Comma before "and" in lists (optional oxford comma)
        # Leave as-is for now
    ]

    # Sentence starters to capitalize
    SENTENCE_STARTERS = [
        r"(?:^|[.!?]\s+)([a-z])",  # After sentence end
        r"(?:^)([a-z])",  # Start of text
    ]

    def __init__(
        self,
        remove_fillers: bool = True,
        handle_corrections: bool = True,
        fix_punctuation: bool = True,
        fix_capitalization: bool = True,
    ):
        self.remove_fillers = remove_fillers
        self.handle_corrections = handle_corrections
        self.fix_punctuation = fix_punctuation
        self.fix_capitalization = fix_capitalization

    def clean(self, text: str) -> CleanupResult:
        """Clean up transcribed text.

        Args:
            text: Raw transcription.

        Returns:
            CleanupResult with cleaned text and list of changes.
        """
        original = text
        changes = []

        if not text:
            return CleanupResult(original="", cleaned="", changes_made=[])

        # 1. Handle corrections first (before removing fillers)
        if self.handle_corrections:
            text, correction_changes = self._handle_corrections(text)
            changes.extend(correction_changes)

        # 2. Remove filler words
        if self.remove_fillers:
            text, filler_changes = self._remove_fillers(text)
            changes.extend(filler_changes)

        # 3. Fix punctuation
        if self.fix_punctuation:
            text, punct_changes = self._fix_punctuation(text)
            changes.extend(punct_changes)

        # 4. Fix capitalization
        if self.fix_capitalization:
            text, cap_changes = self._fix_capitalization(text)
            changes.extend(cap_changes)

        # 5. Final cleanup
        text = text.strip()
        text = re.sub(r"\s+", " ", text)  # Normalize whitespace

        return CleanupResult(
            original=original,
            cleaned=text,
            changes_made=changes,
        )

    def _remove_fillers(self, text: str) -> tuple[str, list[str]]:
        """Remove filler words."""
        changes = []

        for pattern in self.FILLERS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                text = re.sub(pattern, "", text, flags=re.IGNORECASE)
                changes.append(f"Removed filler: {matches[0]}")

        return text, changes

    def _handle_corrections(self, text: str) -> tuple[str, list[str]]:
        """Handle user corrections like 'X, actually Y'."""
        changes = []

        for pattern, replacement in self.CORRECTIONS:
            if re.search(pattern, text, re.IGNORECASE):
                text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
                changes.append("Applied correction")

        return text, changes

    def _fix_punctuation(self, text: str) -> tuple[str, list[str]]:
        """Fix punctuation issues."""
        changes = []

        for pattern, replacement in self.PUNCTUATION_FIXES:
            if re.search(pattern, text):
                original_len = len(text)
                text = re.sub(pattern, replacement, text)
                if len(text) != original_len:
                    changes.append("Fixed punctuation")

        return text, changes

    def _fix_capitalization(self, text: str) -> tuple[str, list[str]]:
        """Fix capitalization."""
        changes = []

        # Capitalize first letter
        if text and text[0].islower():
            text = text[0].upper() + text[1:]
            changes.append("Capitalized start")

        # Capitalize after sentence endings
        def cap_match(m):
            return m.group(0)[:-1] + m.group(1).upper()

        for pattern in self.SENTENCE_STARTERS:
            if re.search(pattern, text):
                text = re.sub(pattern, cap_match, text)

        # Capitalize "I"
        text = re.sub(r"\bi\b", "I", text)

        return text, changes


# Common contractions that Whisper might miss
CONTRACTION_FIXES = {
    r"\bi m\b": "I'm",
    r"\byou re\b": "you're",
    r"\bthey re\b": "they're",
    r"\bwe re\b": "we're",
    r"\bdont\b": "don't",
    r"\bdidnt\b": "didn't",
    r"\bcant\b": "can't",
    r"\bwont\b": "won't",
    r"\bisnt\b": "isn't",
    r"\barent\b": "aren't",
    r"\bwasnt\b": "wasn't",
    r"\bwerent\b": "weren't",
    r"\bive\b": "I've",
    r"\byouve\b": "you've",
    r"\bweve\b": "we've",
    r"\btheyve\b": "they've",
    r"\bshes\b": "she's",
    r"\bhes\b": "he's",
    r"\bits\b(?!\s+\w+ing)": "it's",  # "its" → "it's" but not before gerunds
    r"\bthats\b": "that's",
    r"\bwhats\b": "what's",
    r"\bwhos\b": "who's",
    r"\blets\b": "let's",
}


def fix_contractions(text: str) -> str:
    """Fix common contraction issues."""
    for pattern, replacement in CONTRACTION_FIXES.items():
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    return text
