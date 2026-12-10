"""The clocks a number is split on, and how it is split and rebuilt."""

from __future__ import annotations

import operator
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import Enum
from itertools import combinations
from math import gcd, prod

from aset._errors import InvalidBasisError, InvalidPiecesError, OutOfRangeError, printable

_SMALLEST_CLOCK = 2
"""A clock needs at least two positions to tell numbers apart: one with a single hour
always shows 0."""


def _is_int(value: object) -> bool:
    """Ints, but not bools: True is not a clock with one hour."""
    return isinstance(value, int) and not isinstance(value, bool)


def _is_sequence(value: object) -> bool:
    """Ordered collections such as tuples and lists, but not text."""
    return isinstance(value, Sequence) and not isinstance(value, (str, bytes))


def _clock_sizes(sizes: Sequence[int]) -> tuple[int, ...]:
    """Check that every clock size is an int of at least 2; return them as plain ints."""
    for size in sizes:
        if not _is_int(size):
            msg = f"a clock size must be an int, got {type(size).__name__}"
            raise TypeError(msg)
    # int.__index__ unwraps subclasses without calling methods they may override.
    plain = tuple(int.__index__(size) for size in sizes)
    for size in plain:
        if size < _SMALLEST_CLOCK:
            msg = f"a clock needs at least {_SMALLEST_CLOCK} hours, got {printable(size)}"
            raise InvalidBasisError(msg)
    return plain


def _rebuild(readings: Sequence[tuple[int, int]]) -> int:
    """Find the one number below the product of the clocks that shows every reading.

    Each (reading, size) pair is a promise ("divided by size, it leaves reading"). For
    each clock, `others` is a multiple of every other clock, so it shows 0 on all of them;
    times its inverse on this clock it shows 1 here, and times the reading it shows the
    reading here and still 0 everywhere else. Adding those up keeps every promise.
    """
    total = prod(size for _, size in readings)
    number = 0
    for reading, size in readings:
        others = total // size
        number += reading * others * pow(others, -1, size)
    return number % total


class Overflow(Enum):
    """What arithmetic does with a result outside 0 to capacity - 1."""

    REFUSE = "refuse"
    """Raise OutOfRangeError: a result outside the range is a mistake, not another number.
    To tell, both numbers are rebuilt and the exact result is checked."""

    WRAP = "wrap"
    """Count like a clock: 10 o'clock plus 5 hours is 3 o'clock. Results are taken
    modulo the capacity, as in modular arithmetic, and worked out clock by clock without
    rebuilding the numbers. Not possible with spare clocks, which rely on wrong numbers
    falling outside the range."""


@dataclass(frozen=True, slots=True)
class Recovery:
    """A number rebuilt from its pieces, and which pieces were wrong and corrected.

    Example:
        >>> recovered = Basis(3, 5, 7, spares=(11, 13)).recover((2, 3, 2, 1, 9))
        >>> recovered.number
        23
        >>> recovered.wrong
        (4,)
    """

    number: int
    """The number the pieces were cut from."""

    wrong: tuple[int, ...]
    """Positions of the pieces that were wrong, counting from 0: main clocks first, then
    spares. Empty when every piece was right."""


@dataclass(frozen=True, slots=True, init=False)
class Basis:
    """The clocks a number is split on: whole numbers of 2 or more, no two sharing a factor.

    A clock with *m* hours shows the remainder of a number divided by *m*. Clocks that
    share no factor give every number below the product of their sizes its own set of
    readings, so the readings are enough to get the number back. The product of the main
    clocks is the basis's :attr:`capacity`.

    Spare clocks are insurance. They do not widen the range of numbers: only 0 up to
    :attr:`capacity` - 1 are used, so a lost piece (up to one per spare clock) can be left
    out and the rest still points to a single number. Each spare must be bigger than
    every main clock, so that holds whichever pieces are lost.

    Example:
        >>> clocks = Basis(3, 5, 7)
        >>> clocks.capacity
        105
        >>> clocks.split(23)
        (2, 3, 2)
        >>> clocks.join((2, 3, 2))
        23
        >>> insured = Basis(3, 5, 7, spares=(11, 13))
        >>> insured.capacity
        105
        >>> insured.split(23)
        (2, 3, 2, 1, 10)
        >>> insured.join((2, None, 2, None, 10))
        23
    """

    clocks: tuple[int, ...]
    """The number of hours on each main clock, in the order given."""

    spares: tuple[int, ...]
    """The number of hours on each spare clock, in the order given."""

    overflow: Overflow
    """What arithmetic does with a result outside the range: refuse it unless told to wrap."""

    def __init__(
        self, *clocks: int, spares: Sequence[int] = (), overflow: Overflow = Overflow.REFUSE
    ) -> None:
        """Check the clocks and keep them in the order given."""
        if not clocks:
            msg = "a basis needs at least one clock"
            raise InvalidBasisError(msg)
        if not _is_sequence(spares):
            msg = f"spares must be a sequence of clock sizes, got {type(spares).__name__}"
            raise TypeError(msg)
        main_sizes = _clock_sizes(clocks)
        spare_sizes = _clock_sizes(spares)
        largest = max(main_sizes)
        for size in spare_sizes:
            if size < largest:
                msg = (
                    f"spare clock {printable(size)} is smaller than main clock "
                    f"{printable(largest)}: losing that main clock would leave too few hours "
                    "to tell the numbers apart"
                )
                raise InvalidBasisError(msg)
        for first, second in combinations(main_sizes + spare_sizes, 2):
            shared = gcd(first, second)
            if shared != 1:
                msg = (
                    f"clocks {printable(first)} and {printable(second)} share the factor "
                    f"{printable(shared)}, so different numbers would give the same readings"
                )
                raise InvalidBasisError(msg)
        if not isinstance(overflow, Overflow):
            msg = f"overflow must be an Overflow, got {type(overflow).__name__}"
            raise TypeError(msg)
        if overflow is Overflow.WRAP and spare_sizes:
            msg = (
                "wrapping arithmetic cannot use spare clocks: they catch mistakes by "
                "noticing numbers outside the range, and wrapping never leaves it"
            )
            raise InvalidBasisError(msg)
        object.__setattr__(self, "clocks", main_sizes)
        object.__setattr__(self, "spares", spare_sizes)
        object.__setattr__(self, "overflow", overflow)

    @property
    def capacity(self) -> int:
        """How many numbers can be split: 0 up to capacity - 1. Spare clocks do not count.

        Example:
            >>> Basis(4, 9).capacity
            36
        """
        return prod(self.clocks)

    def split(self, number: int) -> tuple[int, ...]:
        """Cut *number* into pieces: what each clock shows, main clocks first, then spares.

        Only 0 up to :attr:`capacity` - 1 can be split: a bigger number would show the
        same main pieces as a smaller one, so it is refused rather than silently confused.

        Example:
            >>> Basis(3, 5, 7).split(23)
            (2, 3, 2)
        """
        if not _is_int(number):
            msg = f"a number to split must be an int, got {type(number).__name__}"
            raise TypeError(msg)
        value = int.__index__(number)
        if not 0 <= value < self.capacity:
            msg = (
                f"{printable(value)} is outside 0 to {printable(self.capacity - 1)}, "
                f"the numbers clocks {self._sizes(self.clocks)} can tell apart"
            )
            raise OutOfRangeError(msg)
        return tuple(value % size for size in self._all_clocks())

    def join(self, pieces: Sequence[int | None]) -> int:
        """Rebuild the number from its pieces, one per clock, main clocks first.

        A lost piece is given as None. Up to one piece per spare clock may be lost. Pieces
        that point to no number from 0 to :attr:`capacity` - 1 disagree with each other,
        and are refused rather than turned into a wrong number. Wrong pieces are always
        noticed as long as there are no more of them than spare clocks left over after the
        lost ones; more than that can go unnoticed.

        Example:
            >>> Basis(3, 5, 7).join((2, 3, 2))
            23
            >>> Basis(3, 5, 7, spares=(11,)).join((2, None, 2, 1))
            23
        """
        readings = self._check_pieces(pieces)
        number = _rebuild([(reading, size) for _, reading, size in readings])
        if number >= self.capacity:
            msg = (
                f"the pieces disagree: no number from 0 to {printable(self.capacity - 1)} "
                "shows all of them, so at least one piece is wrong"
            )
            raise InvalidPiecesError(msg)
        return number

    def recover(self, pieces: Sequence[int | None]) -> Recovery:
        """Rebuild the number like :meth:`join`, correcting wrong pieces and saying which.

        Spare clocks are a budget: a lost piece costs one, a wrong piece costs two to find
        and correct. With two spare clocks and nothing lost, one wrong piece is found;
        with five spares, two wrong pieces and one lost one. The search tries leaving out
        a few pieces at a time and keeps the only number from 0 to :attr:`capacity` - 1
        that the rest agree on, so it slows down quickly as more pieces may be wrong.

        If more pieces are wrong than the budget allows, the result may be wrong too:
        pieces that disagree that much can look like a different, valid number.

        Example:
            >>> clocks = Basis(3, 5, 7, spares=(11, 13))
            >>> clocks.recover((2, 3, 2, 1, 9))
            Recovery(number=23, wrong=(4,))
            >>> clocks.split(23)[4]
            10
        """
        readings = self._check_pieces(pieces)
        lost = len(self._all_clocks()) - len(readings)
        correctable = (len(self.spares) - lost) // 2
        for count in range(correctable + 1):
            for left_out in combinations(range(len(readings)), count):
                kept = [
                    (reading, size)
                    for position, (_, reading, size) in enumerate(readings)
                    if position not in left_out
                ]
                number = _rebuild(kept)
                # The kept pieces agree by construction. While a wrong piece is still kept,
                # the spares left over notice it and the number falls outside the range;
                # so the first number inside the range is the right one.
                if number < self.capacity:
                    wrong = tuple(
                        index for index, reading, size in readings if number % size != reading
                    )
                    return Recovery(number, wrong)
        msg = "the pieces disagree, and more of them are wrong than the spare clocks can correct"
        raise InvalidPiecesError(msg)

    def add(self, first: Sequence[int], second: Sequence[int]) -> tuple[int, ...]:
        """Add two numbers given as pieces, and return the sum's pieces.

        Example:
            >>> clocks = Basis(3, 5, 7)
            >>> clocks.add(clocks.split(23), clocks.split(10))
            (0, 3, 5)
            >>> clocks.join((0, 3, 5))
            33
        """
        return self._combine(first, second, operator.add, "+")

    def subtract(self, first: Sequence[int], second: Sequence[int]) -> tuple[int, ...]:
        """Subtract the second number from the first and return the difference's pieces.

        Example:
            >>> clocks = Basis(3, 5, 7)
            >>> clocks.join(clocks.subtract(clocks.split(23), clocks.split(10)))
            13
        """
        return self._combine(first, second, operator.sub, "-")

    def multiply(self, first: Sequence[int], second: Sequence[int]) -> tuple[int, ...]:
        """Multiply two numbers given as pieces, and return the product's pieces.

        Example:
            >>> clocks = Basis(3, 5, 7)
            >>> clocks.join(clocks.multiply(clocks.split(7), clocks.split(9)))
            63
        """
        return self._combine(first, second, operator.mul, "*")

    def _combine(
        self,
        first: Sequence[int],
        second: Sequence[int],
        operation: Callable[[int, int], int],
        symbol: str,
    ) -> tuple[int, ...]:
        """Combine two numbers given as pieces, the way the basis's overflow chooses.

        Refusing bases work on the rebuilt numbers, wrapping ones clock by clock.

        Pieces alone cannot show that a result left the range (110 and 5 look the same on
        clocks 3, 5 and 7), so unless the basis wraps, both numbers are rebuilt and the
        exact result is checked. That costs speed and buys never returning a wrong number.
        Rebuilding already checked the pieces, so the checked result is simply split again.
        """
        for pieces in (first, second):
            if _is_sequence(pieces) and any(piece is None for piece in pieces):
                msg = "arithmetic needs every piece: rebuild lost ones with recover first"
                raise InvalidPiecesError(msg)
        if self.overflow is Overflow.REFUSE:
            left, right = self.join(first), self.join(second)
            result = operation(left, right)
            if not 0 <= result < self.capacity:
                msg = (
                    f"{printable(left)} {symbol} {printable(right)} = {printable(result)} "
                    f"is outside 0 to {printable(self.capacity - 1)}"
                )
                raise OutOfRangeError(msg)
            return self.split(result)
        left_pieces = self._check_pieces(first)
        right_pieces = self._check_pieces(second)
        # Both were checked against the same clocks, so they line up position by position.
        return tuple(
            operation(reading, right_pieces[position][1]) % size
            for position, (_, reading, size) in enumerate(left_pieces)
        )

    def _check_pieces(self, pieces: Sequence[int | None]) -> tuple[tuple[int, int, int], ...]:
        """Refuse pieces that do not match the clocks; return (position, piece, clock) triples."""
        if not _is_sequence(pieces):
            msg = f"pieces must be a sequence of ints, got {type(pieces).__name__}"
            raise TypeError(msg)
        clocks = self._all_clocks()
        if len(pieces) != len(clocks):
            msg = f"expected {len(clocks)} pieces, one per clock, got {len(pieces)}"
            raise InvalidPiecesError(msg)
        lost = sum(piece is None for piece in pieces)
        if lost > len(self.spares):
            lost_text = "1 piece is" if lost == 1 else f"{lost} pieces are"
            spare_text = (
                "1 spare clock" if len(self.spares) == 1 else f"{len(self.spares)} spare clocks"
            )
            msg = f"{lost_text} lost, more than the {spare_text} can make up for"
            raise InvalidPiecesError(msg)
        checked = []
        # The lengths match, so each clock's piece is at the same index.
        for index, size in enumerate(clocks):
            piece = pieces[index]
            if piece is None:
                continue
            if not _is_int(piece):
                msg = f"a piece must be an int or None, got {type(piece).__name__}"
                raise TypeError(msg)
            reading = int.__index__(piece)
            if not 0 <= reading < size:
                msg = (
                    f"piece {printable(reading)} does not fit on clock {printable(size)}, "
                    f"which shows 0 to {printable(size - 1)}"
                )
                raise InvalidPiecesError(msg)
            checked.append((index, reading, size))
        return tuple(checked)

    def _all_clocks(self) -> tuple[int, ...]:
        """Return every clock: the main ones first, then the spares."""
        return self.clocks + self.spares

    @staticmethod
    def _sizes(sizes: Sequence[int]) -> str:
        """Return clock sizes as text, e.g. "3, 5, 7"."""
        return ", ".join(map(printable, sizes))

    def __repr__(self) -> str:
        """Return code that rebuilds this basis."""
        arguments = [self._sizes(self.clocks)]
        if self.spares:
            spare = self._sizes(self.spares) + ("," if len(self.spares) == 1 else "")
            arguments.append(f"spares=({spare})")
        if self.overflow is not Overflow.REFUSE:
            arguments.append(f"overflow=Overflow.{self.overflow.name}")
        return f"Basis({', '.join(arguments)})"
