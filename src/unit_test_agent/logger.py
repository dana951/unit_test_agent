"""Logger configuration for unit_test_agent."""

import logging
import sys


class Logger:
    """Logger class for managing application-wide logging configuration."""
    
    _initialized: bool = False
    
    @classmethod
    def setup(cls, level: int = logging.INFO) -> None:
        """
        Set up and configure the root logger for the application.
        
        Args:
            level: Logging level (default: logging.INFO)
        """
        root_logger = logging.getLogger()
        root_logger.setLevel(level)
        
        # Clear existing handlers and set up fresh
        root_logger.handlers.clear()
        
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        
        formatter = logging.Formatter(
            fmt='%(asctime)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)
        cls._initialized = True
    
    @classmethod
    def get_logger(cls, name: str) -> logging.Logger:
        """
        Get a child logger instance for the specified name.
        
        Args:
            name: Name for child logger
        
        Returns:
            Child logger instance
        """
        # Auto-setup if not already configured
        if not cls._initialized:
            cls.setup()
        
        return logging.getLogger(name)


def get_logger(name: str) -> logging.Logger:
    """
    Get a child logger instance for the specified name.
    
    This is a convenience function that wraps Logger.get_logger().
    
    Args:
        name: Name for child logger
    
    Returns:
        Child logger instance
    """
    return Logger.get_logger(name)
