import re
import random

class SpeechPreprocessor:
    """Preprocessor for making text sound more human when read by local TTS.
    
    Functions:
    - Normalize acronyms (EHCP -> E.H.C.P)
    - Expand currency (£600 -> 600 pounds)
    - Macro-chunking (split long sentences into breath groups)
    - Prosody Jitter (slight variation in rate/volume)
    """

    def __init__(self):
        # Common acronyms to expand with dots for better pronunciation
        self.acronyms = {
            r"\bEHCP\b": "E H C P",
            r"\bLGSCO\b": "L G S C O",
            r"\bSENCO\b": "S E N C O",
            r"\bLSA\b": "L S A",
            r"\bEHCPs\b": "E H C P s",
        }

    def normalize(self, text: str) -> str:
        """Apply basic normalization rules."""
        if not text:
            return ""

        # 1. Expand acronyms
        for pattern, replacement in self.acronyms.items():
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

        # 2. Currency expansion
        text = re.sub(r"£(\d+)", r"\1 pounds", text)
        text = re.sub(r"\$(\d+)", r"\1 dollars", text)
        
        # 3. Handle symbols & whitespace
        text = text.replace("—", ", ") # Long dash to pause
        text = text.replace("\r\n", " ").replace("\n", " ")
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text

    def apply_prosody_jitter(self, base_rate: int, base_volume: float) -> tuple[int, float]:
        """Apply a small random jitter to rate and volume for naturalness."""
        # Rate jitter: ±4%
        rate_mod = random.uniform(0.96, 1.04)
        new_rate = int(base_rate * rate_mod)
        
        # Volume jitter: ±3%
        vol_mod = random.uniform(0.97, 1.03)
        new_volume = max(0.1, min(1.0, base_volume * vol_mod))
        
        return new_rate, new_volume

    def chunk(self, text: str, target_words: int = 12) -> list[str]:
        """Split text into manageable chunks (breath groups)."""
        if not text:
            return []

        # Split into sentences first
        sentences = re.split(r"(?<=[.!?])\s+", text)
        chunks = []

        for sentence in sentences:
            words = sentence.split()
            if len(words) <= target_words + 5:
                chunks.append(sentence)
            else:
                # Sub-chunk by commas first
                sub_parts = re.split(r"(?<=,)\s+", sentence)
                current_sub_chunk = []
                
                for part in sub_parts:
                    part_words = part.split()
                    
                    # If this part itself is too long, we must split it by words
                    if len(part_words) > target_words + 5:
                        # Flush current sub chunk
                        if current_sub_chunk:
                            chunks.append(" ".join(current_sub_chunk))
                            current_sub_chunk = []
                        
                        # Split part by word count
                        for i in range(0, len(part_words), target_words):
                            chunks.append(" ".join(part_words[i:i + target_words]))
                    else:
                        # Standard sub-chunking by target count
                        if len(" ".join(current_sub_chunk).split()) + len(part_words) <= target_words + 3:
                            current_sub_chunk.append(part)
                        else:
                            if current_sub_chunk:
                                chunks.append(" ".join(current_sub_chunk))
                            current_sub_chunk = [part]
                            
                if current_sub_chunk:
                    chunks.append(" ".join(current_sub_chunk))

        return [c.strip() for c in chunks if c.strip()]
