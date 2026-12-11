import logging
from logging.handlers import RotatingFileHandler

from app.config import settings, BASE_DIR


def setup_logger() -> logging.Logger:

    logger = logging.getLogger("hireiq")

    if logger.handlers:
        return logger

    log_level = getattr(
        logging,
        settings.LOG_LEVEL.upper(),
        logging.INFO,
    )

    logger.setLevel(log_level)
    logger.propagate = False

    log_path = BASE_DIR / settings.LOG_FILE

    log_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | "
        "%(name)s | %(message)s"
    )

    # Console logging
    console_handler = logging.StreamHandler()

    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)

    # File logging
    file_handler = RotatingFileHandler(
        filename=log_path,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )

    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger


logger = setup_logger()