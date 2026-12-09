"""Functional tests for log_setup.setup_logging."""

import logging

import pytest

from kryptos.log_setup import setup_logging


@pytest.fixture(autouse=True)
def _restore_logger_state():
    """Restore shared logger state so tests here cannot leak propagate/handlers."""
    names = ("kryptos", "test_custom_format")
    saved = {
        n: (logging.getLogger(n).propagate, list(logging.getLogger(n).handlers), logging.getLogger(n).level)
        for n in names
    }
    yield
    for n, (prop, handlers, level) in saved.items():
        lg = logging.getLogger(n)
        lg.propagate = prop
        lg.handlers[:] = handlers
        lg.setLevel(level)


def _kryptos_handlers(logger):
    return [h for h in logger.handlers if getattr(h, "_kryptos_handler", False)]


class TestLogSetup:
    def test_default_logger(self):
        """setup_logging() gives the 'kryptos' logger: INFO, one _kryptos_handler, propagate False."""
        logger = setup_logging()

        assert logger.name == "kryptos"
        assert logger.level == logging.INFO
        handlers = _kryptos_handlers(logger)
        assert len(handlers) == 1
        assert logger.propagate is False

    def test_debug_level(self):
        """setup_logging(level='DEBUG') gives logger with level DEBUG."""
        logger = setup_logging(level="DEBUG")
        assert logger.level == logging.DEBUG

    def test_invalid_level_fallback(self):
        """setup_logging(level='INVALID') gives logger with level INFO (fallback)."""
        logger = setup_logging(level="INVALID")
        assert logger.level == logging.INFO

    def test_warning_level_int(self):
        """setup_logging(level=logging.WARNING) gives logger with level WARNING."""
        logger = setup_logging(level=logging.WARNING)
        assert logger.level == logging.WARNING

    def test_custom_format(self):
        """setup_logging(fmt='%(levelname)s') gives handler formatter with format '%(levelname)s'."""
        logger = setup_logging(fmt="%(levelname)s", logger_name="test_custom_format")

        handlers = _kryptos_handlers(logger)
        assert len(handlers) == 1
        formatter = handlers[0].formatter
        assert formatter._fmt == "%(levelname)s"

    def test_custom_logger_name(self):
        """setup_logging(logger_name='custom') gives logger with name 'custom'."""
        logger = setup_logging(logger_name="custom")
        assert logger.name == "custom"

    def test_propagate_true(self):
        """setup_logging(propagate=True) gives logger with propagate True."""
        logger = setup_logging(propagate=True)
        assert logger.propagate is True

    def test_force_replace_handler(self):
        """setup_logging(force=True) called twice gives logger with exactly 1 handler (replaces previous)."""
        logger1 = setup_logging(force=True)
        logger2 = setup_logging(force=True)

        # Should be the same logger instance
        assert logger1 is logger2
        handlers = _kryptos_handlers(logger2)
        assert len(handlers) == 1
