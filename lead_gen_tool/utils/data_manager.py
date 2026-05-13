"""
Data Manager
Handles persistent storage, session management, and data operations.
"""

import json
import logging
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime

logger = logging.getLogger("DataManager")

DATA_DIR = Path("data")
SESSION_FILE = DATA_DIR / "autosave_session.json"


class DataManager:
    """
    Manages lead data persistence:
    - Auto-saving sessions
    - Loading previous sessions
    - Deduplication
    - Data validation
    """

    def __init__(self):
        DATA_DIR.mkdir(exist_ok=True)

    def save_session(self, query: str, leads: List[Dict]) -> bool:
        """Save current session to disk."""
        try:
            data = {
                "version": "1.0",
                "query": query,
                "saved_at": datetime.now().isoformat(),
                "total": len(leads),
                "leads": leads
            }
            with open(SESSION_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            logger.info(f"Session saved: {len(leads)} leads")
            return True
        except Exception as e:
            logger.error(f"Session save failed: {e}")
            return False

    def load_session(self) -> Optional[Dict]:
        """Load the most recent saved session."""
        try:
            if not SESSION_FILE.exists():
                return None
            with open(SESSION_FILE, encoding="utf-8") as f:
                data = json.load(f)
            logger.info(f"Loaded session: {data.get('total', 0)} leads")
            return data
        except Exception as e:
            logger.error(f"Session load failed: {e}")
            return None

    def clear_session(self):
        """Delete the saved session file."""
        try:
            if SESSION_FILE.exists():
                SESSION_FILE.unlink()
        except Exception as e:
            logger.error(f"Could not clear session: {e}")

    def deduplicate(self, leads: List[Dict]) -> List[Dict]:
        """Remove duplicate leads based on name + phone combo."""
        seen = set()
        unique = []
        for lead in leads:
            key = f"{lead.get('name','').lower()}|{lead.get('phone','')}"
            if key not in seen:
                seen.add(key)
                unique.append(lead)
        removed = len(leads) - len(unique)
        if removed:
            logger.info(f"Removed {removed} duplicate leads")
        return unique

    def validate_lead(self, lead: Dict) -> bool:
        """Check if a lead has minimum required fields."""
        return bool(lead.get("name") and len(lead["name"]) > 1)
