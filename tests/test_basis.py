from math import lcm

import pytest
from hypothesis import given
from hypothesis import strategies as st

from aset import Basis, InvalidBasisError


class _Int(int):
    pass


class _LyingInt(int):
    """An int subclass that claims to be big enough."""

    def __lt__(self, other: object) -> bool:
        return False


class TestValidBases:
    def test_keeps_the_clocks_in_the_order_given(self) -> None:
        assert Basis(7, 3, 5).clocks == (7, 3, 5)

    def test_capacity_is_the_product_of_the_clock_sizes(self) -> None:
        assert Basis(3, 5, 7).capacity == 105

    def test_a_single_clock_is_a_basis(self) -> None:
        assert Basis(12).capacity == 12

    def test_sizes_need_not_be_prime_only_share_no_factor(self) -> None:
        assert Basis(4, 9, 25).capacity == 900

    def test_repr_rebuilds_the_basis(self) -> None:
        assert repr(Basis(3, 5, 7)) == "Basis(3, 5, 7)"

    def test_equal_clocks_make_equal_bases(self) -> None:
        assert Basis(3, 5) == Basis(3, 5)
        assert hash(Basis(3, 5)) == hash(Basis(3, 5))
        assert Basis(3, 5) != Basis(5, 3)

    def test_a_basis_cannot_be_changed(self) -> None:
        basis = Basis(3, 5)
        with pytest.raises(AttributeError):
            basis.clocks = (7,)  # type: ignore[misc]

    def test_an_int_subclass_is_stored_as_a_plain_int(self) -> None:
        assert type(Basis(_Int(3)).clocks[0]) is int


class TestInvalidBases:
    def test_clocks_that_share_a_factor_are_refused(self) -> None:
        with pytest.raises(InvalidBasisError) as error:
            Basis(5, 4, 6)

        assert str(error.value) == (
            "clocks 4 and 6 share the factor 2, so different numbers would give the same readings"
        )

    def test_the_same_clock_twice_shares_its_own_size(self) -> None:
        with pytest.raises(InvalidBasisError) as error:
            Basis(5, 5)

        assert str(error.value) == (
            "clocks 5 and 5 share the factor 5, so different numbers would give the same readings"
        )

    @pytest.mark.parametrize("size", [1, 0, -3])
    def test_a_clock_needs_at_least_two_hours(self, size: int) -> None:
        with pytest.raises(InvalidBasisError) as error:
            Basis(3, size)

        assert str(error.value) == f"a clock needs at least 2 hours, got {size}"

    def test_a_basis_needs_at_least_one_clock(self) -> None:
        with pytest.raises(InvalidBasisError) as error:
            Basis()

        assert str(error.value) == "a basis needs at least one clock"

    @pytest.mark.parametrize(("size", "type_name"), [(True, "bool"), (3.0, "float"), ("3", "str")])
    def test_a_clock_size_must_be_an_int(self, size: object, type_name: str) -> None:
        with pytest.raises(TypeError) as error:
            Basis(5, size)  # type: ignore[arg-type]

        assert str(error.value) == f"a clock size must be an int, got {type_name}"

    def test_an_int_subclass_cannot_slip_past_the_size_check(self) -> None:
        with pytest.raises(InvalidBasisError):
            Basis(_LyingInt(1))


PRIMES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29)


@st.composite
def coprime_sizes(draw: st.DrawFn) -> list[int]:
    """Clock sizes that share no factor by construction: powers of different primes,
    sometimes with the first two merged into one composite clock."""
    primes = draw(st.lists(st.sampled_from(PRIMES), min_size=1, max_size=5, unique=True))
    sizes = [prime ** draw(st.integers(min_value=1, max_value=3)) for prime in primes]
    if len(sizes) >= 2 and draw(st.booleans()):
        sizes = [sizes[0] * sizes[1], *sizes[2:]]
    return draw(st.permutations(sizes))


@st.composite
def sizes_sharing_a_factor(draw: st.DrawFn) -> list[int]:
    """Clock sizes where one is a multiple of another, so the two share a factor."""
    sizes = draw(coprime_sizes())
    copied = draw(st.sampled_from(sizes))
    multiple = copied * draw(st.integers(min_value=1, max_value=5))
    return draw(st.permutations([*sizes, multiple]))


@given(coprime_sizes())
def test_clocks_sharing_no_factor_hold_their_least_common_multiple(sizes: list[int]) -> None:
    # They first line up again only after the product of their sizes, so no size is wasted.
    assert Basis(*sizes).capacity == lcm(*sizes)


@given(sizes_sharing_a_factor())
def test_clocks_sharing_a_factor_are_always_refused(sizes: list[int]) -> None:
    with pytest.raises(InvalidBasisError):
        Basis(*sizes)


@pytest.mark.usefixtures("default_int_print_limit")
def test_an_error_about_a_huge_clock_still_explains_itself() -> None:
    with pytest.raises(InvalidBasisError) as error:
        Basis(2, 2 * 10**5000)

    assert str(error.value) == (
        "clocks 2 and <number too large to print> share the factor 2, "
        "so different numbers would give the same readings"
    )


class TestSpareClocks:
    def test_spare_clocks_are_kept_apart_from_the_main_ones(self) -> None:
        basis = Basis(3, 5, 7, spares=(11, 13))

        assert basis.clocks == (3, 5, 7)
        assert basis.spares == (11, 13)

    def test_spare_clocks_do_not_widen_the_range(self) -> None:
        assert Basis(3, 5, 7, spares=(11, 13)).capacity == 105

    def test_a_basis_has_no_spare_clocks_unless_told(self) -> None:
        assert Basis(3, 5, 7).spares == ()

    def test_repr_rebuilds_a_basis_with_spare_clocks(self) -> None:
        assert repr(Basis(3, 5, 7, spares=(11, 13))) == "Basis(3, 5, 7, spares=(11, 13))"
        assert repr(Basis(3, 5, 7, spares=(11,))) == "Basis(3, 5, 7, spares=(11,))"

    def test_a_list_of_spare_clocks_is_kept_as_a_tuple(self) -> None:
        assert Basis(3, 5, spares=[7]).spares == (7,)

    def test_a_spare_clock_bigger_than_every_main_one_is_accepted(self) -> None:
        assert Basis(4, 9, spares=(11,)).spares == (11,)

    def test_a_spare_clock_must_not_share_a_factor_with_a_main_one(self) -> None:
        with pytest.raises(InvalidBasisError) as error:
            Basis(3, 5, 7, spares=(14,))

        assert str(error.value) == (
            "clocks 7 and 14 share the factor 7, so different numbers would give the same readings"
        )

    def test_a_spare_clock_smaller_than_a_main_one_is_refused(self) -> None:
        with pytest.raises(InvalidBasisError) as error:
            Basis(5, 7, 11, spares=(3,))

        assert str(error.value) == (
            "spare clock 3 is smaller than main clock 11: losing that main clock would leave "
            "too few hours to tell the numbers apart"
        )

    def test_a_spare_clock_needs_at_least_two_hours(self) -> None:
        with pytest.raises(InvalidBasisError) as error:
            Basis(3, spares=(1,))

        assert str(error.value) == "a clock needs at least 2 hours, got 1"

    @pytest.mark.parametrize(("spare", "type_name"), [(11, "int"), ("11", "str")])
    def test_spares_must_be_a_sequence(self, spare: object, type_name: str) -> None:
        with pytest.raises(TypeError) as error:
            Basis(3, 5, spares=spare)  # type: ignore[arg-type]

        assert str(error.value) == f"spares must be a sequence of clock sizes, got {type_name}"

    def test_a_spare_clock_size_must_be_an_int(self) -> None:
        with pytest.raises(TypeError) as error:
            Basis(3, 5, spares=(11.0,))  # type: ignore[arg-type]

        assert str(error.value) == "a clock size must be an int, got float"

    def test_bases_with_different_spare_clocks_differ(self) -> None:
        assert Basis(3, 5, spares=(7,)) != Basis(3, 5, spares=(11,))
        assert Basis(3, 5, spares=(7,)) != Basis(3, 5, 7)


def test_a_spare_clock_the_same_size_as_a_main_one_shares_its_factor() -> None:
    with pytest.raises(InvalidBasisError) as error:
        Basis(3, 7, spares=(7,))

    assert str(error.value) == (
        "clocks 7 and 7 share the factor 7, so different numbers would give the same readings"
    )
