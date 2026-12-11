# Aset

**Split a number into remainders, compute on them, and rebuild it.** Even when some
remainders are lost or wrong, as long as a few spare ones were kept.

> Status: alpha. The API may still change before 1.0.

## Install

```sh
pip install aset-rns
```

or `uv add aset-rns`, and then `import aset`: PyPI does not allow the name `aset` itself.
Requires Python 3.11 or newer; no other dependencies.

## The idea, on clocks

Take three clocks with 3, 5 and 7 hours on their faces, all starting at zero. After 23
hours they show 2, 3 and 2: the remainders of 23 divided by 3, 5 and 7. Every number from
0 to 104 (3 × 5 × 7 = 105) gives a different set of readings, so the readings are enough
to get the number back.

```python
>>> from aset import Basis
>>> clocks = Basis(3, 5, 7)
>>> clocks.split(23)
(2, 3, 2)
>>> clocks.join((2, 3, 2))
23

```

The readings can be added and multiplied clock by clock, with no carrying between them.
Add a spare clock or two, and the number survives losing a reading, or catches one that
is wrong.

This is a residue number system (RNS), and with spare clocks a redundant one (RRNS).

## Arithmetic on the pieces

Pieces can be added, subtracted and multiplied, and the result comes back as pieces:

```python
>>> sum_pieces = clocks.add(clocks.split(23), clocks.split(10))
>>> sum_pieces
(0, 3, 5)
>>> clocks.join(sum_pieces)
33

```

A result outside 0 to 104 is refused: on clocks 3, 5 and 7 the pieces of 110 are the
same as the pieces of 5, so returning them would silently give a wrong number.

```python
>>> clocks.add(clocks.split(100), clocks.split(10))
Traceback (most recent call last):
    ...
aset.OutOfRangeError: 100 + 10 = 110 is outside 0 to 104

```

Pieces alone cannot show that a result left the range, so to refuse it aset rebuilds the
numbers and checks the exact result. That is slower, and never wrong.

aset is built for correctness, learning and modelling, not for speed: in Python, plain
ints are faster than pieces in either mode. Residue arithmetic pays off in hardware, where
each clock is its own narrow channel and no carry crosses between them; wrapping
arithmetic below works that way, clock by clock, without rebuilding the numbers.

If you want results to wrap around like a clock (10 o'clock plus 5 hours is 3 o'clock),
as in modular arithmetic, say so:

```python
>>> from aset import Overflow
>>> clock = Basis(3, 5, 7, overflow=Overflow.WRAP)
>>> clock.join(clock.add(clock.split(100), clock.split(10)))
5

```

## Spare clocks

Spare clocks are insurance. They do not let you split bigger numbers: with main clocks 3,
5 and 7 you still use only 0 to 104. But every spare clock lets one piece go missing, and
the pieces left still point to a single number. A lost piece is written as `None`:

```python
>>> insured = Basis(3, 5, 7, spares=(11, 13))
>>> insured.split(23)
(2, 3, 2, 1, 10)
>>> insured.join((2, None, 2, None, 10))
23

```

The unused room above 104 also works as an alarm. As long as no more pieces are wrong
than there are spare clocks left over after the lost ones, `join` always notices and
refuses them instead of returning a wrong number. More wrong pieces than that can go
unnoticed.

Each spare clock must be bigger than every main clock, so it does not matter which pieces
are lost. Not sure how many to take? As many spare clocks as main ones is a safe start.

Spare clocks cannot be combined with `Overflow.WRAP`: they notice mistakes by spotting
numbers outside the range, and wrapping never leaves it.

## Correcting a wrong piece

With two spare clocks, `recover` goes further than noticing a wrong piece: it finds which
one is wrong and says so. Positions count from 0, main clocks first:

```python
>>> insured.recover((2, 3, 2, 1, 9))
Recovery(number=23, wrong=(4,))

```

Spare clocks are a budget: a lost piece costs one, and a wrong piece costs two to find
and correct. With three spare clocks, one lost piece and one wrong piece can both be
handled; with two, only one of them.

## Why the name Aset?

Aset, known in Greek as Isis, is an Egyptian goddess. In the myth her husband Wsir
(Osiris) was cut into pieces that were scattered across Egypt. Aset searched for the
pieces and gathered them, and although one was never found, she brought him back to
life. This library does the same with a number: it is cut into pieces, and it comes back
whole, even with a piece missing.

## Development

Requires [uv](https://docs.astral.sh/uv/).

```sh
uv sync
make install-hooks  # checks on commit, the full gate on push
make gate           # lint, strict type checks, tests with coverage and doctests
```

`make mutate` runs mutation testing and `make gate-matrix` runs the tests on every
supported Python. To propose a change, see
[`CONTRIBUTING.md`](https://github.com/MartaBBRM/aset/blob/main/CONTRIBUTING.md).
For what changed in each release, see
[`CHANGELOG.md`](https://github.com/MartaBBRM/aset/blob/main/CHANGELOG.md).

## License

[MIT](https://github.com/MartaBBRM/aset/blob/main/LICENSE) © 2026 Marta Błahuta
