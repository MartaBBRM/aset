import operator
from collections.abc import Callable

import pytest
from hypothesis import assume, given
from hypothesis import strategies as st

from aset import Basis, InvalidBasisError, InvalidPiecesError, OutOfRangeError, Overflow

CLOCKS = Basis(3, 5, 7)
INSURED = Basis(3, 5, 7, spares=(11, 13))
WRAPPING = Basis(3, 5, 7, overflow=Overflow.WRAP)


class TestRefusingOverflow:
    def test_adds_clock_by_clock(self) -> None:
        assert CLOCKS.add(CLOCKS.split(23), CLOCKS.split(10)) == (0, 3, 5)

    def test_subtracts_clock_by_clock(self) -> None:
        assert CLOCKS.subtract(CLOCKS.split(23), CLOCKS.split(10)) == CLOCKS.split(13)

    def test_multiplies_clock_by_clock(self) -> None:
        assert CLOCKS.multiply(CLOCKS.split(7), CLOCKS.split(9)) == CLOCKS.split(63)

    def test_spare_clocks_are_kept_in_step(self) -> None:
        assert INSURED.add(INSURED.split(23), INSURED.split(10)) == INSURED.split(33)

    def test_a_sum_outside_the_range_is_refused(self) -> None:
        with pytest.raises(OutOfRangeError) as error:
            CLOCKS.add(CLOCKS.split(100), CLOCKS.split(10))

        assert str(error.value) == "100 + 10 = 110 is outside 0 to 104"

    def test_a_negative_difference_is_refused(self) -> None:
        with pytest.raises(OutOfRangeError) as error:
            CLOCKS.subtract(CLOCKS.split(5), CLOCKS.split(10))

        assert str(error.value) == "5 - 10 = -5 is outside 0 to 104"

    def test_a_product_outside_the_range_is_refused(self) -> None:
        with pytest.raises(OutOfRangeError) as error:
            CLOCKS.multiply(CLOCKS.split(15), CLOCKS.split(7))

        assert str(error.value) == "15 * 7 = 105 is outside 0 to 104"

    def test_the_largest_number_in_the_range_is_a_valid_result(self) -> None:
        assert CLOCKS.add(CLOCKS.split(100), CLOCKS.split(4)) == CLOCKS.split(104)

    def test_a_wrong_piece_is_noticed_before_adding(self) -> None:
        with pytest.raises(InvalidPiecesError):
            INSURED.add((2, 3, 2, 1, 9), INSURED.split(10))

    def test_arithmetic_needs_every_piece(self) -> None:
        with pytest.raises(InvalidPiecesError) as error:
            INSURED.add((2, None, 2, 1, 10), INSURED.split(10))  # type: ignore[arg-type]

        assert str(error.value) == (
            "arithmetic needs every piece: rebuild lost ones with recover first"
        )

    def test_a_lost_second_number_piece_is_refused_too(self) -> None:
        with pytest.raises(InvalidPiecesError):
            INSURED.add(INSURED.split(10), (2, None, 2, 1, 10))  # type: ignore[arg-type]


class TestWrappingOverflow:
    def test_a_sum_past_the_range_wraps_around_like_a_clock(self) -> None:
        assert WRAPPING.add(WRAPPING.split(100), WRAPPING.split(10)) == WRAPPING.split(5)

    def test_a_negative_difference_wraps_around(self) -> None:
        assert WRAPPING.subtract(WRAPPING.split(5), WRAPPING.split(10)) == WRAPPING.split(100)

    def test_a_product_past_the_range_wraps_around(self) -> None:
        assert WRAPPING.multiply(WRAPPING.split(15), WRAPPING.split(7)) == WRAPPING.split(0)

    def test_wrapping_arithmetic_needs_every_piece_too(self) -> None:
        with pytest.raises(InvalidPiecesError):
            WRAPPING.add((2, None, 2), WRAPPING.split(10))  # type: ignore[arg-type]

    def test_pieces_must_still_fit_their_clocks(self) -> None:
        with pytest.raises(InvalidPiecesError):
            WRAPPING.add((2, 5, 2), WRAPPING.split(10))

    def test_wrapping_cannot_use_spare_clocks(self) -> None:
        with pytest.raises(InvalidBasisError) as error:
            Basis(3, 5, 7, spares=(11,), overflow=Overflow.WRAP)

        assert str(error.value) == (
            "wrapping arithmetic cannot use spare clocks: they catch mistakes by noticing "
            "numbers outside the range, and wrapping never leaves it"
        )


class TestOverflowSetting:
    def test_refusing_is_the_default(self) -> None:
        assert CLOCKS.overflow is Overflow.REFUSE

    def test_overflow_must_be_an_overflow(self) -> None:
        with pytest.raises(TypeError) as error:
            Basis(3, 5, overflow="wrap")  # type: ignore[arg-type]

        assert str(error.value) == "overflow must be an Overflow, got str"

    def test_repr_names_wrapping(self) -> None:
        assert repr(WRAPPING) == "Basis(3, 5, 7, overflow=Overflow.WRAP)"

    def test_bases_that_differ_only_in_overflow_are_different(self) -> None:
        assert Basis(3, 5, 7) != WRAPPING


PRIMES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29)
OPERATIONS: list[tuple[str, Callable[[int, int], int]]] = [
    ("add", operator.add),
    ("subtract", operator.sub),
    ("multiply", operator.mul),
]


prime_sets = st.lists(st.sampled_from(PRIMES), min_size=1, max_size=5, unique=True)


@st.composite
def bases(draw: st.DrawFn, overflow: Overflow) -> Basis:
    """Bases without spare clocks, from a single clock up to five."""
    return Basis(*draw(prime_sets), overflow=overflow)


@st.composite
def insured_bases(draw: st.DrawFn) -> Basis:
    """Refusing bases with at least one spare clock, each bigger than every main clock."""
    primes = sorted(draw(prime_sets.filter(lambda primes: len(primes) >= 2)))
    spares = draw(st.integers(min_value=1, max_value=len(primes) - 1))
    return Basis(*primes[:-spares], spares=tuple(primes[-spares:]))


@st.composite
def two_numbers(
    draw: st.DrawFn, basis_strategy: st.SearchStrategy[Basis]
) -> tuple[Basis, int, int]:
    """A basis and two numbers it can split."""
    basis = draw(basis_strategy)
    numbers = st.integers(min_value=0, max_value=basis.capacity - 1)
    return basis, draw(numbers), draw(numbers)


refusing = st.one_of(bases(Overflow.REFUSE), insured_bases())


@pytest.mark.parametrize(("name", "operation"), OPERATIONS)
@given(case=two_numbers(refusing))
def test_a_result_in_the_range_matches_ordinary_arithmetic_on_every_clock(
    name: str, operation: Callable[[int, int], int], case: tuple[Basis, int, int]
) -> None:
    # With spare clocks this also shows their pieces stay in step with the main ones.
    basis, left, right = case
    result = operation(left, right)
    assume(0 <= result < basis.capacity)
    assert getattr(basis, name)(basis.split(left), basis.split(right)) == basis.split(result)


@pytest.mark.parametrize(("name", "operation"), OPERATIONS)
@given(case=two_numbers(refusing))
def test_a_result_outside_the_range_is_always_refused(
    name: str, operation: Callable[[int, int], int], case: tuple[Basis, int, int]
) -> None:
    basis, left, right = case
    assume(not 0 <= operation(left, right) < basis.capacity)
    with pytest.raises(OutOfRangeError):
        getattr(basis, name)(basis.split(left), basis.split(right))


@pytest.mark.parametrize(("name", "operation"), OPERATIONS)
@given(case=two_numbers(bases(Overflow.WRAP)))
def test_wrapping_arithmetic_matches_arithmetic_modulo_the_capacity(
    name: str, operation: Callable[[int, int], int], case: tuple[Basis, int, int]
) -> None:
    basis, left, right = case
    expected = operation(left, right) % basis.capacity
    assert getattr(basis, name)(basis.split(left), basis.split(right)) == basis.split(expected)
