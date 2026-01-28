"""Interaction archiving - The long-term memory layer."""

import os
import json
import datetime
from typing import Any, Dict, Optional

class InteractionLogger:
    """Logs STT and TTS interactions for future agentic grounding.
    
    Addresses:
    - #2 JSON Persistence (Source of Truth)
    - #3 Markdown Export (Human Readable)
    - #29 Interaction Logger (Feature integration)
    """
    
    def __init__(self, base_dir: str = "user_data/logs"):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)
        
    def log_interaction(
        self, 
        original: str, 
        cleaned: str, 
        duration: float, 
        app_focus: Optional[str] = None,
        confidence: float = 1.0,
        interaction_type: str = "STT"
    ):
        """Log a transcription or TTS interaction.
        
        Args:
            original: Raw input (or output if TTS)
            cleaned: Polished text
            duration: time in seconds
            app_focus: Title of the active window
            confidence: Model confidence score
            interaction_type: 'STT' or 'TTS'
        """
        now = datetime.datetime.now()
        timestamp = now.isoformat()
        date_str = now.strftime("%Y-%m-%d")
        
        entry = {
            "timestamp": timestamp,
            "type": interaction_type,
            "original": original,
            "cleaned": cleaned,
            "duration": duration,
            "app_focus": app_focus,
            "confidence": confidence
        }
        
        # 1. JSON Persistence (Source of Truth for Agents)
        jsonl_path = os.path.join(self.base_dir, f"history_{date_str}.jsonl")
        try:
            with open(jsonl_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")
        except Exception as e:
            print(f"Error logging to JSONL: {e}")
            
        # 2. Markdown Export (Human Readable Archive)
        md_path = os.path.join(self.base_dir, f"history_{date_str}.md")
        try:
            is_new = not os.path.exists(md_path)
            with open(md_path, "a", encoding="utf-8") as f:
                if is_new:
                    f.write(f"# SenseiSpeech History - {date_str}\n\n")
                
                header_time = now.strftime("%H:%M:%S")
                icon = "🎙️" if interaction_type == "STT" else "🔊"
                f.write(f"## {icon} [{header_time}] {app_focus or 'System'}\n")
                f.write(f"- **Voice**: \"{original}\"\n")
                f.write(f"- **Clean**: \"{cleaned}\"\n")
                f.write(f"- **Stats**: {duration:.1f}s | {confidence*100:.0f}% confidence\n\n")
        except Exception as e:
            print(f"Error logging to Markdown: {e}")

    def get_logs_for_date(self, date_str: str) -> list[Dict[str, Any]]:
        """Retrieve logs for a specific date (YYYY-MM-DD)."""
        jsonl_path = os.path.join(self.base_dir, f"history_{date_str}.jsonl")
        logs = []
        if os.path.exists(jsonl_path):
            with open(jsonl_path, "r", encoding="utf-8") as f:
                for line in f:
                    logs.append(json.loads(line))
        return logs

    def get_all_log_files(self) -> list[str]:
        """Get list of all log file dates available."""
        dates = []
        if os.path.exists(self.base_dir):
            for filename in os.listdir(self.base_dir):
                if filename.startswith("history_") and filename.endswith(".jsonl"):
                    # Extract date from "history_YYYY-MM-DD.jsonl"
                    date_str = filename[8:-6]  # Remove "history_" and ".jsonl"
                    dates.append(date_str)
        return sorted(dates, reverse=True)  # Most recent first

    def search(self, query: str, max_results: int = 50) -> list[Dict[str, Any]]:
        """Search through all interaction logs.

        Args:
            query: Search string (case-insensitive)
            max_results: Maximum number of results to return

        Returns:
            List of matching log entries with their dates
        """
        results = []
        query_lower = query.lower()

        for date_str in self.get_all_log_files():
            logs = self.get_logs_for_date(date_str)
            for entry in logs:
                # Search in original and cleaned text
                original = entry.get("original", "").lower()
                cleaned = entry.get("cleaned", "").lower()
                app_focus = entry.get("app_focus", "").lower() if entry.get("app_focus") else ""

                if query_lower in original or query_lower in cleaned or query_lower in app_focus:
                    # Add date info to result
                    entry_with_date = entry.copy()
                    entry_with_date["_date"] = date_str
                    results.append(entry_with_date)

                    if len(results) >= max_results:
                        return results

        return results

    def get_recent_logs(self, limit: int = 20) -> list[Dict[str, Any]]:
        """Get the most recent log entries across all dates.

        Args:
            limit: Maximum number of entries to return

        Returns:
            List of recent log entries with their dates
        """
        results = []

        for date_str in self.get_all_log_files():
            logs = self.get_logs_for_date(date_str)
            for entry in reversed(logs):  # Most recent first within day
                entry_with_date = entry.copy()
                entry_with_date["_date"] = date_str
                results.append(entry_with_date)

                if len(results) >= limit:
                    return results

        return results

    def extract_vocabulary(self, max_words: int = 100, min_frequency: int = 2) -> list[str]:
        """Extract frequently used vocabulary from interaction logs.

        This is used for "Accent Priming - Learning from Logs" (Feature #6).
        The extracted words are passed to Whisper's initial_prompt to improve
        transcription accuracy for the user's specific vocabulary and accent.

        Args:
            max_words: Maximum number of words to return
            min_frequency: Minimum number of occurrences required

        Returns:
            List of frequently used words, sorted by frequency (most frequent first)
        """
        import re
        from collections import Counter

        # Common stop words to exclude (these don't help with accent priming)
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'is', 'are', 'was', 'were', 'be', 'been',
            'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
            'could', 'should', 'may', 'might', 'must', 'shall', 'can', 'need',
            'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him', 'her',
            'us', 'them', 'my', 'your', 'his', 'its', 'our', 'their', 'this',
            'that', 'these', 'those', 'what', 'which', 'who', 'whom', 'whose',
            'where', 'when', 'why', 'how', 'all', 'each', 'every', 'both',
            'few', 'more', 'most', 'other', 'some', 'such', 'no', 'not', 'only',
            'same', 'so', 'than', 'too', 'very', 'just', 'also', 'now', 'here',
            'there', 'then', 'once', 'if', 'as', 'into', 'out', 'up', 'down',
            'about', 'over', 'under', 'again', 'further', 'through', 'during',
            'before', 'after', 'above', 'below', 'between', 'while'
        }

        word_counter = Counter()

        # Process all log files
        for date_str in self.get_all_log_files():
            logs = self.get_logs_for_date(date_str)
            for entry in logs:
                # Use the cleaned text preferably, fall back to original
                text = entry.get("cleaned", entry.get("original", ""))

                # Extract words (alphanumeric, including hyphenated and apostrophe words)
                words = re.findall(r"[a-zA-Z][a-zA-Z'-]*[a-zA-Z]|[a-zA-Z]", text.lower())

                # Count words that aren't stop words and are at least 2 chars
                for word in words:
                    if word not in stop_words and len(word) >= 2:
                        word_counter[word] += 1

        # Filter by minimum frequency and get most common
        frequent_words = [
            word for word, count in word_counter.most_common(max_words * 2)
            if count >= min_frequency
        ][:max_words]

        return frequent_words

    def get_learned_prompt(self, max_words: int = 50) -> Optional[str]:
        """Get a prompt string of learned vocabulary for Whisper.

        This is the main entry point for Feature #6: Accent Priming - Learning from Logs.
        It extracts frequently used words from interaction history and formats them
        as a comma-separated string suitable for Whisper's initial_prompt parameter.

        Args:
            max_words: Maximum number of vocabulary words to include

        Returns:
            Comma-separated string of learned vocabulary, or None if insufficient data
        """
        vocab = self.extract_vocabulary(max_words=max_words, min_frequency=2)

        if not vocab:
            return None

        # Return as comma-separated string for Whisper's initial_prompt
        return ", ".join(vocab)
