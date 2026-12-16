import logging
import sys
from typing import Optional

_CONFIGURED = False

def setup_logging(level: str = "INFO") -> None:
    """Configure root logging once for the whole app."""
    global _CONFIGURED

    if _CONFIGURED:
        return

    numeric_level = getattr(logging, level.upper(), logging.INFO)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter(
            fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )

    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(numeric_level)
    root.addHandler(handler)

    _CONFIGURED = True

def get_logger(name: Optional[str] = None) -> logging.Logger:
    """Return a named logger. Sets up logging on first use."""
    setup_logging()
    return logging.getLogger(name or "folder_agent")