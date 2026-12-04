"""Client Inbox Triage: shared NLP helpers (NLTK part)."""
from pathlib import Path as _Path

import nltk as _nltk

_DATA = _Path(__file__).resolve().parent.parent / "nltk_data"
if _DATA.is_dir() and str(_DATA) not in _nltk.data.path:
    _nltk.data.path.insert(0, str(_DATA))
