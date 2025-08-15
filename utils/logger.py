import os
import sys
from loguru import logger
from config.settings import settings


def setup_logger():
    """Setup and configure logger"""
    # Remove default logger
    logger.remove()

    # Console logging
    logger.add(
        sys.stdout,
        level=settings.log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        colorize=True
    )

    # File logging
    log_dir = os.path.dirname(settings.log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    logger.add(
        settings.log_file,
        level=settings.log_level,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        rotation="10 MB",
        retention="7 days",
        compression="zip"
    )

    # Add extra context for debugging
    logger.configure(extra={"app": "ecommerce-mcp"})

    return logger


# Initialize logger
setup_logger()

# Export configured logger
__all__ = ["logger"]