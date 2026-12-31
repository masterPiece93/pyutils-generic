"""
Unit tests for the top-level `pyutils_generic` package.

Covers:
    * __version__            - single source of truth (installed distribution metadata)
    * elf                    - deprecated deferred-call helper
    * __all_builtin_types__  - deprecated module attribute
"""
import functools
import importlib
import importlib.metadata
import unittest
import warnings
from unittest import mock

import pyutils_generic


class TestVersion(unittest.TestCase):

    def test_version_matches_distribution_metadata(self):
        try:
            expected = importlib.metadata.version("pyutils_generic")
        except importlib.metadata.PackageNotFoundError:
            expected = "0.0.0+unknown"
        self.assertEqual(pyutils_generic.__version__, expected)

    def test_version_is_exported(self):
        self.assertIn("__version__", pyutils_generic.__all__)


class TestElf(unittest.TestCase):

    def test_deprecated(self):
        with self.assertWarnsRegex(DeprecationWarning, "functools.partial"):
            pyutils_generic.elf(len)

    def test_deferred_call(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            delayed = pyutils_generic.elf(lambda items, i: items[i])([1, 2], 1)
        self.assertEqual(delayed(), 2)
        self.assertEqual(delayed("ignored", key="ignored"), 2)

    def test_errors_surface_on_call_not_on_creation(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            delayed = pyutils_generic.elf(lambda items, i: items[i])([1, 2], 9)
        with self.assertRaises(IndexError):
            delayed()

    def test_partial_is_equivalent(self):
        delayed = functools.partial(lambda items, i: items[i], [1, 2], 1)
        self.assertEqual(delayed(), 2)


class TestDeprecatedModuleAttributes(unittest.TestCase):

    def test_all_builtin_types_warns_and_still_works(self):
        with self.assertWarns(DeprecationWarning):
            types_list = pyutils_generic.__all_builtin_types__
        self.assertIn(int, types_list)
        self.assertIn(dict, types_list)

    def test_unknown_attribute_raises(self):
        with self.assertRaises(AttributeError):
            pyutils_generic.does_not_exist  # noqa: B018  pylint: disable=pointless-statement



class TestVersionFallback(unittest.TestCase):

    def test_version_when_package_is_not_installed(self):
        # Running from a source checkout without `pip install`: no distribution metadata.
        self.addCleanup(importlib.reload, pyutils_generic)
        with mock.patch(
            "importlib.metadata.version",
            side_effect=importlib.metadata.PackageNotFoundError("pyutils_generic"),
        ):
            importlib.reload(pyutils_generic)
        self.assertEqual(pyutils_generic.__version__, "0.0.0+unknown")


if __name__ == "__main__":
    unittest.main()
