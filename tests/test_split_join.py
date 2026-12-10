import pytest
from hypothesis import assume, given
from hypothesis import strategies as st

from aset import Basis, InvalidPiecesError, OutOfRangeError

CLOCKS = Basis(3, 5, 7)


class _HijackingInt(int):
    """An int subclass that would change remainders if its own methods were used."""

    def __mod__(self, other: object) -> int:
        return 0

    def __lt__(self, other: object) -> bool:
        return False


class TestSplit:
    def test_each_piece_is_what_its_clock_shows(self) -> None:
        assert CLOCKS.split(23) == (2, 3, 2)

    def test_zero_shows_zero_on_every_clock(self) -> None:
        assert CLOCKS.split(0) == (0, 0, 0)

    def test_the_largest_number_the_clocks_tell_apart(self) -> None:
        assert CLOCKS.split(104) == (2, 4, 6)

    def test_pieces_follow_the_order_of_the_clocks(self) -> None:
        assert Basis(7, 3, 5).split(23) == (2, 2, 3)

    @pytest.mark.parametrize("number", [105, -1])
    def test_a_number_outside_the_range_is_refused(self, number: int) -> None:
        with pytest.raises(OutOfRangeError) as error:
            CLOCKS.split(number)

        assert str(error.value) == (
            f"{number} is outside 0 to 104, the numbers clocks 3, 5, 7 can tell apart"
        )

    @pytest.mark.parametrize(
        ("number", "type_name"), [(True, "bool"), (2.0, "float"), ("2", "str")]
    )
    def test_a_number_to_split_must_be_an_int(self, number: object, type_name: str) -> None:
        with pytest.raises(TypeError) as error:
            CLOCKS.split(number)  # type: ignore[arg-type]

        assert str(error.value) == f"a number to split must be an int, got {type_name}"

    def test_an_int_subclass_cannot_change_the_pieces(self) -> None:
        assert CLOCKS.split(_HijackingInt(23)) == (2, 3, 2)

    def test_an_int_subclass_cannot_slip_past_the_range_check(self) -> None:
        with pytest.raises(OutOfRangeError):
            CLOCKS.split(_HijackingInt(-1))


INSURED = Basis(3, 5, 7, spares=(11, 13))


class TestSpareClocks:
    def test_split_gives_a_piece_for_every_clock_main_first(self) -> None:
        assert INSURED.split(23) == (2, 3, 2, 1, 10)

    def test_all_pieces_give_back_the_number(self) -> None:
        assert INSURED.join((2, 3, 2, 1, 10)) == 23

    def test_a_lost_main_piece_is_made_up_for(self) -> None:
        assert INSURED.join((2, None, 2, 1, 10)) == 23

    def test_as_many_pieces_can_be_lost_as_there_are_spare_clocks(self) -> None:
        assert INSURED.join((None, None, 2, 1, 10)) == 23
        assert INSURED.join((2, 3, 2, None, None)) == 23

    def test_losing_more_pieces_than_spare_clocks_is_refused(self) -> None:
        with pytest.raises(InvalidPiecesError) as error:
            INSURED.join((None, None, None, 1, 10))

        assert str(error.value) == "3 pieces are lost, more than the 2 spare clocks can make up for"

    def test_without_spare_clocks_no_piece_may_be_lost(self) -> None:
        with pytest.raises(InvalidPiecesError) as error:
            CLOCKS.join((2, None, 2))

        assert str(error.value) == "1 piece is lost, more than the 0 spare clocks can make up for"

    def test_with_one_spare_clock_two_lost_pieces_are_too_many(self) -> None:
        with pytest.raises(InvalidPiecesError) as error:
            Basis(3, 5, 7, spares=(11,)).join((None, None, 2, 1))

        assert str(error.value) == "2 pieces are lost, more than the 1 spare clock can make up for"

    def test_a_wrong_piece_is_noticed(self) -> None:
        with pytest.raises(InvalidPiecesError) as error:
            INSURED.join((2, 3, 2, 1, 9))

        assert str(error.value) == (
            "the pieces disagree: no number from 0 to 104 shows all of them, "
            "so at least one piece is wrong"
        )

    def test_pieces_pointing_just_past_the_range_are_refused(self) -> None:
        # What clocks 3, 5, 7, 11 and 13 show after 105 hours: no number below 105.
        with pytest.raises(InvalidPiecesError):
            INSURED.join((0, 0, 0, 6, 1))

    def test_the_number_must_be_in_the_range_of_the_main_clocks(self) -> None:
        with pytest.raises(OutOfRangeError) as error:
            INSURED.split(105)

        assert str(error.value) == (
            "105 is outside 0 to 104, the numbers clocks 3, 5, 7 can tell apart"
        )


class TestJoin:
    def test_rebuilds_the_number_from_its_pieces(self) -> None:
        assert CLOCKS.join((2, 3, 2)) == 23

    def test_accepts_a_list_as_well_as_a_tuple(self) -> None:
        assert CLOCKS.join([2, 3, 2]) == 23

    def test_a_single_clock_gives_back_its_reading(self) -> None:
        assert Basis(12).join((7,)) == 7

    def test_follows_the_order_of_the_clocks(self) -> None:
        assert Basis(7, 3, 5).join((2, 2, 3)) == 23

    @pytest.mark.parametrize("pieces", [(2, 3), (2, 3, 2, 1)])
    def test_needs_one_piece_per_clock(self, pieces: tuple[int, ...]) -> None:
        with pytest.raises(InvalidPiecesError) as error:
            CLOCKS.join(pieces)

        assert str(error.value) == f"expected 3 pieces, one per clock, got {len(pieces)}"

    @pytest.mark.parametrize(("pieces", "piece", "size"), [((2, 5, 2), 5, 5), ((2, 3, -1), -1, 7)])
    def test_a_piece_must_fit_on_its_clock(
        self, pieces: tuple[int, ...], piece: int, size: int
    ) -> None:
        with pytest.raises(InvalidPiecesError) as error:
            CLOCKS.join(pieces)

        assert str(error.value) == (
            f"piece {piece} does not fit on clock {size}, which shows 0 to {size - 1}"
        )

    @pytest.mark.parametrize(("piece", "type_name"), [(True, "bool"), (2.0, "float")])
    def test_a_piece_must_be_an_int(self, piece: object, type_name: str) -> None:
        with pytest.raises(TypeError) as error:
            CLOCKS.join((piece, 3, 2))  # type: ignore[arg-type]

        assert str(error.value) == f"a piece must be an int or None, got {type_name}"

    @pytest.mark.parametrize(("pieces", "type_name"), [("232", "str"), ({2, 3}, "set")])
    def test_pieces_must_come_in_order(self, pieces: object, type_name: str) -> None:
        with pytest.raises(TypeError) as error:
            CLOCKS.join(pieces)  # type: ignore[arg-type]

        assert str(error.value) == f"pieces must be a sequence of ints, got {type_name}"

    def test_an_int_subclass_cannot_slip_past_the_fit_check(self) -> None:
        with pytest.raises(InvalidPiecesError):
            CLOCKS.join((2, 3, _HijackingInt(-1)))


PRIMES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)

bases = st.lists(st.sampled_from(PRIMES), min_size=1, max_size=6, unique=True).map(
    lambda primes: Basis(*primes)
)


@st.composite
def numbers_in_range(draw: st.DrawFn) -> tuple[Basis, int]:
    basis = draw(bases)
    return basis, draw(st.integers(min_value=0, max_value=basis.capacity - 1))


@st.composite
def valid_pieces(draw: st.DrawFn) -> tuple[Basis, tuple[int, ...]]:
    basis = draw(bases)
    pieces = tuple(draw(st.integers(min_value=0, max_value=size - 1)) for size in basis.clocks)
    return basis, pieces


@given(numbers_in_range())
def test_joining_the_pieces_gives_back_the_number(case: tuple[Basis, int]) -> None:
    basis, number = case
    assert basis.join(basis.split(number)) == number


@given(valid_pieces())
def test_every_set_of_pieces_belongs_to_exactly_one_number(
    case: tuple[Basis, tuple[int, ...]],
) -> None:
    basis, pieces = case
    assert basis.split(basis.join(pieces)) == pieces


insured_bases = st.lists(st.sampled_from(PRIMES), min_size=2, max_size=7, unique=True).flatmap(
    lambda primes: st.integers(min_value=1, max_value=len(primes) - 1).map(
        lambda spares: Basis(*sorted(primes)[:-spares], spares=tuple(sorted(primes)[-spares:]))
    )
)


@st.composite
def numbers_with_lost_pieces(draw: st.DrawFn) -> tuple[Basis, int, tuple[int | None, ...]]:
    """A number split on a basis with spare clocks, with up to one piece lost per spare."""
    basis = draw(insured_bases)
    number = draw(st.integers(min_value=0, max_value=basis.capacity - 1))
    pieces: list[int | None] = list(basis.split(number))
    for index in draw(
        st.lists(st.integers(0, len(pieces) - 1), max_size=len(basis.spares), unique=True)
    ):
        pieces[index] = None
    return basis, number, tuple(pieces)


@st.composite
def numbers_with_one_wrong_piece(draw: st.DrawFn) -> tuple[Basis, tuple[int, ...]]:
    """A number split on a basis with spare clocks, with exactly one piece changed."""
    basis = draw(insured_bases)
    number = draw(st.integers(min_value=0, max_value=basis.capacity - 1))
    pieces = list(basis.split(number))
    index = draw(st.integers(0, len(pieces) - 1))
    size = (basis.clocks + basis.spares)[index]
    wrong = draw(st.integers(0, size - 1))
    assume(wrong != pieces[index])
    pieces[index] = wrong
    return basis, tuple(pieces)


@given(numbers_with_lost_pieces())
def test_up_to_one_lost_piece_per_spare_clock_is_made_up_for(
    case: tuple[Basis, int, tuple[int | None, ...]],
) -> None:
    basis, number, pieces = case
    assert basis.join(pieces) == number


@given(numbers_with_one_wrong_piece())
def test_a_single_wrong_piece_never_passes_unnoticed(case: tuple[Basis, tuple[int, ...]]) -> None:
    basis, pieces = case
    with pytest.raises(InvalidPiecesError):
        basis.join(pieces)


@given(numbers_in_range())
def test_each_piece_is_the_remainder_on_its_clock(case: tuple[Basis, int]) -> None:
    basis, number = case
    assert basis.split(number) == tuple(number % size for size in basis.clocks)


@pytest.mark.usefixtures("default_int_print_limit")
def test_refusing_a_huge_number_still_explains_itself() -> None:
    with pytest.raises(OutOfRangeError) as error:
        CLOCKS.split(10**5000)

    assert str(error.value) == (
        "<number too large to print> is outside 0 to 104, the numbers clocks 3, 5, 7 can tell apart"
    )


@st.composite
def numbers_outside_the_range(draw: st.DrawFn) -> tuple[Basis, int]:
    """A basis and a number it cannot split: negative, or at least its capacity."""
    basis = draw(st.one_of(bases, insured_bases))
    number = draw(
        st.one_of(
            st.integers(max_value=-1),
            st.integers(min_value=basis.capacity, max_value=basis.capacity * 10**6),
        )
    )
    return basis, number


@st.composite
def pieces_from_the_unused_room(draw: st.DrawFn) -> tuple[Basis, tuple[int, ...]]:
    """What every clock of an insured basis shows for a number above its range."""
    basis = draw(insured_bases)
    clocks = basis.clocks + basis.spares
    total = 1
    for size in clocks:
        total *= size
    number = draw(st.integers(min_value=basis.capacity, max_value=total - 1))
    return basis, tuple(number % size for size in clocks)


@given(numbers_outside_the_range())
def test_a_number_outside_the_range_is_never_split(case: tuple[Basis, int]) -> None:
    basis, number = case
    with pytest.raises(OutOfRangeError):
        basis.split(number)


@given(pieces_from_the_unused_room())
def test_pieces_pointing_into_the_unused_room_are_always_refused(
    case: tuple[Basis, tuple[int, ...]],
) -> None:
    basis, pieces = case
    with pytest.raises(InvalidPiecesError):
        basis.join(pieces)


@st.composite
def pieces_with_noticeable_mistakes(draw: st.DrawFn) -> tuple[Basis, tuple[int | None, ...]]:
    """A split number with some pieces lost and at least one changed, but no more changed
    than the spare clocks left over after the lost ones."""
    basis = draw(insured_bases)
    number = draw(st.integers(min_value=0, max_value=basis.capacity - 1))
    pieces: list[int | None] = list(basis.split(number))
    lost_count = draw(st.integers(min_value=0, max_value=len(basis.spares) - 1))
    wrong_count = draw(st.integers(min_value=1, max_value=len(basis.spares) - lost_count))
    positions = draw(st.permutations(range(len(pieces))))
    clocks = basis.clocks + basis.spares
    for index in positions[:wrong_count]:
        size = clocks[index]
        pieces[index] = (pieces[index] + draw(st.integers(1, size - 1))) % size  # type: ignore[operator]
    for index in positions[wrong_count : wrong_count + lost_count]:
        pieces[index] = None
    return basis, tuple(pieces)


@given(pieces_with_noticeable_mistakes())
def test_wrong_pieces_are_always_noticed_within_the_spare_clocks_left(
    case: tuple[Basis, tuple[int | None, ...]],
) -> None:
    basis, pieces = case
    with pytest.raises(InvalidPiecesError):
        basis.join(pieces)
