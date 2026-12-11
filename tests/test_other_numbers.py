from collections.abc import Iterator

import pytest

from aset import Basis, Recovery

_MISSING = pytest.mark.xfail(strict=True, raises=TypeError)


class _Whole:
    """A whole number that is not an int, as NumPy integers are."""

    def __init__(self, value: int) -> None:
        self.value = value

    def __index__(self) -> int:
        return self.value


class _NotWhole:
    """Offers __index__ but refuses it, as a NumPy array holding one float does."""

    def __index__(self) -> int:
        raise TypeError


class _Column:
    """An ordered collection that is not a Sequence, as a NumPy array is."""

    def __init__(self, *values: object) -> None:
        self.values = values

    def __iter__(self) -> Iterator[object]:
        return iter(self.values)

    def __len__(self) -> int:
        return len(self.values)


class TestWholeNumbersThatAreNotInts:
    @_MISSING
    def test_clock_sizes(self) -> None:
        clocks = Basis(_Whole(3), _Whole(5), spares=(_Whole(7),))  # type: ignore[arg-type]
        assert clocks.clocks == (3, 5)
        assert clocks.spares == (7,)
        assert all(type(size) is int for size in clocks.clocks + clocks.spares)

    @_MISSING
    def test_a_number_to_split(self) -> None:
        assert Basis(3, 5, 7).split(_Whole(23)) == (2, 3, 2)  # type: ignore[arg-type]

    @_MISSING
    def test_pieces(self) -> None:
        assert Basis(3, 5, 7).join((_Whole(2), _Whole(3), _Whole(2))) == 23  # type: ignore[arg-type]

    def test_a_clock_size_that_refuses_to_be_whole(self) -> None:
        with pytest.raises(TypeError) as error:
            Basis(5, _NotWhole())  # type: ignore[arg-type]
        assert str(error.value) == "a clock size must be an int, got _NotWhole"

    def test_a_piece_that_refuses_to_be_whole(self) -> None:
        with pytest.raises(TypeError) as error:
            Basis(3, 5, 7).join((2, _NotWhole(), 2))  # type: ignore[arg-type]
        assert str(error.value) == "a piece must be an int or None, got _NotWhole"


class TestOrderedCollectionsThatAreNotSequences:
    @_MISSING
    def test_spare_clocks(self) -> None:
        assert Basis(3, 5, spares=_Column(7, 11)).spares == (7, 11)  # type: ignore[arg-type]

    @_MISSING
    def test_pieces_to_join(self) -> None:
        assert Basis(3, 5, 7).join(_Column(2, 3, 2)) == 23  # type: ignore[arg-type]

    @_MISSING
    def test_pieces_to_recover(self) -> None:
        clocks = Basis(3, 5, 7, spares=(11, 13))
        assert clocks.recover(_Column(2, 3, 2, 1, 9)) == Recovery(23, (4,))  # type: ignore[arg-type]

    @_MISSING
    def test_pieces_to_add(self) -> None:
        clocks = Basis(3, 5, 7)
        assert clocks.add(_Column(1, 0, 3), _Column(2, 0, 6)) == (0, 0, 2)  # type: ignore[arg-type]

    @_MISSING
    def test_pieces_from_a_generator_are_read_once(self) -> None:
        clocks = Basis(3, 5, 7)
        assert clocks.add((piece for piece in (1, 0, 3)), (2, 0, 6)) == (0, 0, 2)  # type: ignore[arg-type]
