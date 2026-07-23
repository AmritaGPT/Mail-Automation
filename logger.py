"""
logger.py - Centralized logging module for Mail-Automation.

Provides:
  - Rotating file handler (max 5MB, up to 3 backups)
  - Colored console output via colorlog
  - Structured JSON logging for machine-readable audit trails
  - A single get_logger() factory used by all modules
"""

import logging
import logging.handlers
import os
import json
import traceback
from datetime import datetime, timezone

import config

# ---------------------------------------------------------------------------
# ANSI / colorlog color mapping (falls back gracefully if colorlog missing)
# ---------------------------------------------------------------------------
try:
    import colorlog  # type: ignore

    _COLORS = {
        "DEBUG": "cyan",
        "INFO": "green",
        "WARNING": "yellow",
        "ERROR": "red",
        "CRITICAL": "bold_red",
    }

    def _make_console_formatter() -> logging.Formatter:
        return colorlog.ColoredFormatter(
            "%(log_color)s%(asctime)s [%(levelname)-8s] %(name)s: %(message)s%(reset)s",
            datefmt="%Y-%m-%d %H:%M:%S",
            log_colors=_COLORS,
        )

except ImportError:  # colorlog not installed → plain formatter
    def _make_console_formatter() -> logging.Formatter:  # type: ignore[misc]
        return logging.Formatter(
            "%(asctime)s [%(levelname)-8s] %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )


# ---------------------------------------------------------------------------
# JSON formatter for the rotating file handler
# ---------------------------------------------------------------------------
class _JsonFormatter(logging.Formatter):
    """Emits each log record as a single JSON line (newline-delimited JSON)."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry: dict = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "message": record.getMessage(),
        }

        # Attach exception info when present
        if record.exc_info:
            log_entry["exception"] = {
                "type": record.exc_info[0].__name__ if record.exc_info[0] else None,
                "message": str(record.exc_info[1]),
                "traceback": traceback.format_exception(*record.exc_info),
            }

        # Attach any extra fields pushed via LoggerAdapter or extra={}
        _standard_keys = {
            "args", "asctime", "created", "exc_info", "exc_text", "filename",
            "funcName", "id", "levelname", "levelno", "lineno", "module",
            "msecs", "message", "msg", "name", "pathname", "process",
            "processName", "relativeCreated", "stack_info", "thread",
            "threadName",
        }
        for key, value in record.__dict__.items():
            if key not in _standard_keys:
                log_entry[key] = value

        return json.dumps(log_entry, default=str, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Internal registry to avoid duplicate handlers on repeated get_logger() calls
# ---------------------------------------------------------------------------
_configured_loggers: set = set()


def get_logger(name: str = "mail_automation") -> logging.Logger:
    """
    Returns a named Logger instance configured with:
      - Rotating JSON file handler  → LOG_FILE_PATH (from config)
      - Colored/plain console handler → stderr

    Safe to call multiple times with the same name (idempotent).

    Args:
        name: Logger name, typically ``__name__`` of the calling module.

    Returns:
        logging.Logger: Configured logger instance.
    """
    logger = logging.getLogger(name)

    if name in _configured_loggers:
        return logger

    logger.setLevel(getattr(logging, config.LOG_LEVEL, logging.INFO))

    # ------------------------------------------------------------------
    # 1. Rotating JSON file handler
    # ------------------------------------------------------------------
    log_dir = os.path.dirname(config.LOG_FILE_PATH)
    if log_dir:
        os.makedirs(log_dir, exist_ok=True)

    file_handler = logging.handlers.RotatingFileHandler(
        filename=config.LOG_FILE_PATH,
        maxBytes=config.LOG_MAX_BYTES,
        backupCount=config.LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(_JsonFormatter())

    # ------------------------------------------------------------------
    # 2. Colored (or plain) console handler
    # ------------------------------------------------------------------
    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, config.LOG_CONSOLE_LEVEL, logging.INFO))
    console_handler.setFormatter(_make_console_formatter())

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    # Prevent messages from propagating to the root logger (avoids duplicates)
    logger.propagate = False

    _configured_loggers.add(name)
    return logger


# ---------------------------------------------------------------------------
# Convenience: module-level logger for quick imports
# ---------------------------------------------------------------------------
log = get_logger("mail_automation")
