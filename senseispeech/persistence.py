"""JSON Persistence layer for settings and metadata."""

import os
import json
from typing import Any, Dict, Optional

class JsonPersistence:
    """Handles loading and saving structured data to JSON."""
    
    def __init__(self, file_path: str):
        self.file_path = file_path
        self._data: Dict[str, Any] = {}
        self.load()
        
    def load(self) -> Dict[str, Any]:
        """Load data from file."""
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, "r", encoding="utf-8") as f:
                    self._data = json.load(f)
            except Exception as e:
                print(f"Error loading {self.file_path}: {e}")
                self._data = {}
        return self._data
        
    def save(self) -> bool:
        """Save current data to file."""
        try:
            os.makedirs(os.path.dirname(self.file_path), exist_ok=True)
            with open(self.file_path, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=4)
            return True
        except Exception as e:
            print(f"Error saving {self.file_path}: {e}")
            return False
            
    def get(self, key: str, default: Any = None) -> Any:
        """Get a value by key."""
        return self._data.get(key, default)
        
    def set(self, key: str, value: Any):
        """Set a value and save."""
        self._data[key] = value
        self.save()

    @property
    def data(self) -> Dict[str, Any]:
        return self._data
