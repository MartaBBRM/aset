# Changelog

Notable changes to aset. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-11

First public release, on PyPI as `aset-rns` and imported as `aset`.

### Added

- `Basis`: the clocks a number is split on, each of 2 hours or more and no two sharing a
  factor, with optional spare clocks, each bigger than every main clock.
  `Basis.capacity` is how many numbers it can split.
- `Basis.split` and `Basis.join`: cut a number from 0 to `capacity` - 1 into pieces and
  rebuild it. Up to one piece per spare clock may be lost (`None`). Wrong pieces are
  noticed and refused as long as there are no more of them than spare clocks left after
  the lost ones; more can go unnoticed.
- `Basis.recover` and `Recovery`: correct wrong pieces, two spare clocks per wrong piece,
  and say which positions were wrong.
- `Basis.add`, `Basis.subtract` and `Basis.multiply` on pieces. `Overflow.REFUSE` (the
  default) refuses a result outside the range; `Overflow.WRAP` wraps it around, as in
  modular arithmetic, and cannot be combined with spare clocks.
- Clock sizes, numbers and pieces may be ints or other whole numbers such as NumPy
  integers, and spares and pieces may come in any ordered collection, such as a NumPy
  array. NumPy is not a dependency.
- `AsetError`, the base of `InvalidBasisError`, `InvalidPiecesError` and
  `OutOfRangeError`, which are also `ValueError`. Values of the wrong type raise
  `TypeError`.

[Unreleased]: https://github.com/MartaBBRM/aset/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/MartaBBRM/aset/releases/tag/v0.1.0
