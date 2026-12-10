"""Errors raised by aset."""

from __future__ import annotations


class AsetError(Exception):
    """Base class for every error aset raises on purpose."""


class InvalidBasisError(AsetError, ValueError):
    """The clocks cannot work together: one is too small, or two share a factor."""


class OutOfRangeError(AsetError, ValueError):
    """A number is too big (or negative) for the clocks to tell it apart from others."""


class InvalidPiecesError(AsetError, ValueError):
    """Pieces that do not match the clocks: too many, too few, or one off its clock."""


def printable(number: int) -> str:
    """Show *number*, or a placeholder when Python refuses to print integers that large."""
    try:
        return str(number)
    except ValueError:
        return "<number too large to print>"
