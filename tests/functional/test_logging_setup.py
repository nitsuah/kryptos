"""Tests for logging setup idempotence."""

import logging

from kryptos.log_setup import setup_logging


def test_setup_logging_idempotent():
    logger = setup_logging(level="INFO", logger_name="kryptos.test")
    before = len(logger.handlers)
    logger2 = setup_logging(level="DEBUG", logger_name="kryptos.test")
    after = len(logger2.handlers)
    assert before == after  # no duplicate handlers
    assert logger is logger2
    assert logger.level == logger2.level


def test_setup_logging_preserves_unrelated_handler():
    name = "kryptos.test.unrelated"
    logger = logging.getLogger(name)
    logger.handlers.clear()
    # Add an unrelated handler first
    unrelated = logging.StreamHandler()
    unrelated.setFormatter(logging.Formatter("UNRELATED %(message)s"))
    logger.addHandler(unrelated)
    try:
        # setup_logging should add exactly one Kryptos handler and keep the unrelated
        result = setup_logging(level="INFO", logger_name=name)
        kryptos_handlers = [h for h in result.handlers if getattr(h, "_kryptos_handler", False)]
        assert len(kryptos_handlers) == 1
        assert unrelated in result.handlers
    finally:
        for h in list(result.handlers):
            result.removeHandler(h)


def test_setup_logging_force_replaces_handler():
    name = "kryptos.test.force"
    logger = logging.getLogger(name)
    logger.handlers.clear()
    # Create initial marked handler with old format
    logger = setup_logging(level="INFO", logger_name=name, fmt="OLD %(message)s")
    old_kryptos = [h for h in logger.handlers if getattr(h, "_kryptos_handler", False)]
    assert len(old_kryptos) == 1
    old_handler = old_kryptos[0]
    old_formatter = old_handler.formatter
    try:
        # force=True should replace the handler with new formatter
        result = setup_logging(level="DEBUG", logger_name=name, fmt="NEW %(message)s", force=True)
        new_kryptos = [h for h in result.handlers if getattr(h, "_kryptos_handler", False)]
        assert len(new_kryptos) == 1
        new_handler = new_kryptos[0]
        assert new_handler is not old_handler  # replaced, not duplicated
        assert new_handler.formatter._fmt == "NEW %(message)s"
        assert old_formatter._fmt == "OLD %(message)s"
    finally:
        for h in list(result.handlers):
            result.removeHandler(h)
