"""Offline document search with versioned citations and a rebuildable graph."""
from .library import KnowledgeError, Library
from .models import chat_model, extract_first

__version__ = "0.2.0"
__all__ = ["KnowledgeError", "Library", "chat_model", "extract_first", "__version__"]
