"""Split a number into remainders, compute on them, and rebuild it.

A number is cut into pieces: its remainders after division by a few small numbers. The
pieces can be added and multiplied on their own, and the number comes back from them,
even when some pieces are lost or wrong if spare pieces were kept.
"""

from aset._basis import Basis, Overflow, Recovery
from aset._errors import AsetError, InvalidBasisError, InvalidPiecesError, OutOfRangeError

__version__ = "0.2.0.dev0"

__all__ = [
    "AsetError",
    "Basis",
    "InvalidBasisError",
    "InvalidPiecesError",
    "OutOfRangeError",
    "Overflow",
    "Recovery",
    "__version__",
]

# Report errors as `aset.X` in tracebacks rather than `aset._errors.X`.
for _error in (AsetError, InvalidBasisError, InvalidPiecesError, OutOfRangeError):
    _error.__module__ = __name__
del _error
