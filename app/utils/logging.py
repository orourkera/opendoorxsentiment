"""Logging configuration utilities."""
from __future__ import annotations

import json
import logging
import sys
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict

from rich.console import Console
from rich.logging import RichHandler


@dataclass
class LogConfig:
    """Configuration for logging."""

    level: str = 'INFO'
    json_logs: bool = False


def setup_logging(config: LogConfig | None = None) -> None:
    """Configure application-wide logging."""

    cfg = config or LogConfig()
    if cfg.json_logs:
        handler = JsonLogHandler()
        logging.basicConfig(level=cfg.level, handlers=[handler])
    else:
        console = Console(stderr=True)
        handler = RichHandler(console=console, show_time=True, show_path=False, markup=True)
        logging.basicConfig(
            level=cfg.level,
            format="%(message)s",
            datefmt="[%X]",
            handlers=[handler],
        )


class JsonLogHandler(logging.Handler):
    """Simple JSON log handler for ingestion jobs."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            payload: Dict[str, Any] = {
                'timestamp': datetime.utcnow().isoformat(),
                'level': record.levelname,
                'name': record.name,
                'message': record.getMessage(),
            }
            if record.exc_info:
                payload['exc_info'] = self.formatException(record.exc_info)
            sys.stderr.write(json.dumps(payload) + '\n')
        except Exception:  # pragma: no cover - logging errors shouldn't crash app
            self.handleError(record)


__all__ = ['setup_logging', 'LogConfig']
