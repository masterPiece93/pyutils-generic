"""
Runs the doctests embedded in the package's docstrings as part of the unittest suite,
so `python -m unittest discover` (and therefore CI and coverage) executes them.

Add a module to DOCTEST_MODULES when it gains doctests.
"""
import doctest

from pyutils_generic import colored

DOCTEST_MODULES = (colored,)


def load_tests(loader, tests, ignore):  # pylint: disable=unused-argument
    for module in DOCTEST_MODULES:
        tests.addTests(doctest.DocTestSuite(module))
    return tests
