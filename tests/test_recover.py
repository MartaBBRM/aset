import pytest
from hypothesis import given
from hypothesis import strategies as st

from aset import Basis, InvalidPiecesError, Recovery

INSURED = Basis(3, 5, 7, spares=(11, 13))
CANNOT_CORRECT = "the pieces disagree, and more of them are wrong than the spare clocks can correct"


class TestRecover:
    def test_right_pieces_need_no_correction(self) -> None:
        assert INSURED.recover((2, 3, 2, 1, 10)) == Recovery(23, ())

    def test_a_wrong_main_piece_is_found_and_corrected(self) -> None:
        assert INSURED.recover((2, 4, 2, 1, 10)) == Recovery(23, (1,))

    def test_a_wrong_spare_piece_is_found_and_corrected(self) -> None:
        assert INSURED.recover((2, 3, 2, 1, 9)) == Recovery(23, (4,))

    def test_a_lost_piece_costs_one_spare_and_a_wrong_one_two(self) -> None:
        clocks = Basis(3, 5, 7, spares=(11, 13, 17))

        assert clocks.recover((2, None, 2, 1, 10, 0)) == Recovery(23, (5,))

    def test_one_spare_clock_notices_a_wrong_piece_but_cannot_correct_it(self) -> None:
        with pytest.raises(InvalidPiecesError) as error:
            Basis(3, 5, 7, spares=(11,)).recover((2, 3, 2, 2))

        assert str(error.value) == CANNOT_CORRECT

    def test_a_lost_piece_leaves_too_little_to_correct_a_wrong_one(self) -> None:
        with pytest.raises(InvalidPiecesError) as error:
            INSURED.recover((2, None, 2, 1, 9))

        assert str(error.value) == CANNOT_CORRECT

    def test_pieces_pointing_just_past_the_range_are_not_recovered(self) -> None:
        # What clocks 3, 5, 7, 11 and 13 show after 105 hours: no number below 105.
        with pytest.raises(InvalidPiecesError) as error:
            INSURED.recover((0, 0, 0, 6, 1))

        assert str(error.value) == CANNOT_CORRECT

    def test_the_repr_shows_the_number_and_the_wrong_positions(self) -> None:
        assert repr(Recovery(23, (4,))) == "Recovery(number=23, wrong=(4,))"


PRIMES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)


@st.composite
def damaged_pieces(
    draw: st.DrawFn,
) -> tuple[Basis, int, tuple[int | None, ...], tuple[int, ...]]:
    """A split number with some pieces lost and some changed, within what spares correct."""
    primes = sorted(draw(st.lists(st.sampled_from(PRIMES), min_size=3, max_size=8, unique=True)))
    spares = draw(st.integers(min_value=2, max_value=len(primes) - 1))
    basis = Basis(*primes[:-spares], spares=tuple(primes[-spares:]))
    number = draw(st.integers(min_value=0, max_value=basis.capacity - 1))
    pieces: list[int | None] = list(basis.split(number))
    wrong_count = draw(st.integers(min_value=0, max_value=spares // 2))
    lost_count = draw(st.integers(min_value=0, max_value=spares - 2 * wrong_count))
    positions = draw(st.permutations(range(len(pieces))))
    wrong = tuple(sorted(positions[:wrong_count]))
    for index in wrong:
        size = (basis.clocks + basis.spares)[index]
        pieces[index] = (pieces[index] + draw(st.integers(1, size - 1))) % size  # type: ignore[operator]
    for index in positions[wrong_count : wrong_count + lost_count]:
        pieces[index] = None
    return basis, number, tuple(pieces), wrong


@given(damaged_pieces())
def test_pieces_within_the_budget_are_always_recovered(
    case: tuple[Basis, int, tuple[int | None, ...], tuple[int, ...]],
) -> None:
    basis, number, pieces, wrong = case
    assert basis.recover(pieces) == Recovery(number, wrong)
