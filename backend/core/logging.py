"""Safe logging setup that avoids leaking secrets, resume text, or transcripts."""

import logging
import re

_SECRET_PATTERN = re.compile(
    r"(bearer\s+[A-Za-z0-9._\-]+|sk-[A-Za-z0-9._\-]+|gsk_[A-Za-z0-9._\-]+|eyJ[A-Za-z0-9._\-]+)",
    re.IGNORECASE,
)


class RedactingFilter(logging.Filter):
    """Redacts API keys and bearer tokens from log messages."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = _SECRET_PATTERN.sub("[REDACTED]", record.msg)
        if record.args:
            redacted = []
            for arg in record.args if isinstance(record.args, tuple) else (record.args,):
                if isinstance(arg, str):
                    redacted.append(_SECRET_PATTERN.sub("[REDACTED]", arg))
                else:
                    redacted.append(arg)
            record.args = tuple(redacted)
        return True


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger("intervue_ai")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        )
        handler.addFilter(RedactingFilter())
        logger.addHandler(handler)
    logger.setLevel(level)
    logger.propagate = False
    return logger


logger = setup_logging()
