import pytest

from tools.calculator import calculate


def test_basic_addition():
    result = calculate("10 + 5")

    assert result["success"] is True
    assert result["result"] == 15


def test_multiplication():
    result = calculate("8 * 7")

    assert result["success"] is True
    assert result["result"] == 56


def test_parentheses():
    result = calculate("25 * (10 + 5)")

    assert result["success"] is True
    assert result["result"] == 375


def test_division_by_zero():
    result = calculate("10 / 0")

    assert result["success"] is False
    assert "zero" in result["error"].lower()


def test_invalid_expression():
    result = calculate("hello")

    assert result["success"] is False


def test_unsupported_python_code():
    result = calculate("__import__('os')")

    assert result["success"] is False


def test_empty_expression():
    result = calculate("")

    assert result["success"] is False