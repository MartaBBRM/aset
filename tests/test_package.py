from importlib.metadata import PackageNotFoundError, version

import pytest

import aset
from aset import AsetError, InvalidBasisError, InvalidPiecesError, OutOfRangeError


@pytest.mark.xfail(strict=True, raises=PackageNotFoundError)
def test_installed_version_matches_source() -> None:
    # PyPI does not allow the name "aset", so the package is published as aset-rns.
    assert version("aset-rns") == aset.__version__


def test_errors_can_be_caught_as_aset_errors_or_as_value_errors() -> None:
    assert issubclass(InvalidBasisError, AsetError)
    assert issubclass(InvalidBasisError, ValueError)
    assert issubclass(OutOfRangeError, AsetError)
    assert issubclass(OutOfRangeError, ValueError)
    assert issubclass(InvalidPiecesError, AsetError)
    assert issubclass(InvalidPiecesError, ValueError)


def test_errors_are_reported_under_the_package_name() -> None:
    assert AsetError.__module__ == "aset"
    assert InvalidBasisError.__module__ == "aset"
    assert OutOfRangeError.__module__ == "aset"
    assert InvalidPiecesError.__module__ == "aset"
