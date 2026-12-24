import logging
import sys
import re

class SensitiveFilter(logging.Filter):
    """Filters API keys, tokens, and authorization credentials from logs."""
    SENSITIVE_PATTERNS = [
        re.compile(r"(AIza[0-9A-Za-z-_]{35})"),
        re.compile(r"(Bearer\s+[A-Za-z0-9\-\._~\+\/]+=*)", re.IGNORECASE),
        re.compile(r"(['\"]?api[_-]?key['\"]?\s*[:=]\s*['\"])([^'\"]+)(['\"])", re.IGNORECASE),
    ]

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            for pattern in self.SENSITIVE_PATTERNS:
                record.msg = pattern.sub(r"\1***REDACTED***\3" if pattern.groups == 3 else "***REDACTED***", record.msg)
        return True

def setup_logging(log_level: str = "INFO") -> logging.Logger:
    logger = logging.getLogger("sellerpilot")
    logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))
    
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            fmt="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        handler.setFormatter(formatter)
        handler.addFilter(SensitiveFilter())
        logger.addHandler(handler)
        
    return logger

logger = setup_logging()
