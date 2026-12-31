"""
Unit tests for `pyutils_generic.colored`.

The module's docstrings also contain doctests; those run via `test_doctests.py`.

Covers:
    * Palette.colorize / Palette.register
    * Styleit  - `style >> text`
    * cprint   - print replacement with `.style(...)`
    * main     - demo / doctest command line entry point
"""
import contextlib
import io
import unittest
from unittest import mock

from pyutils_generic import colored
from pyutils_generic.colored import Effects, Palette, Styleit, cprint

ENDC = "\033[0m"


class TestPalette(unittest.TestCase):

    def test_colorize(self):
        self.assertEqual(Palette.RED.colorize("x"), f"\033[31mx{ENDC}")

    def test_register_new_member(self):
        member = Palette.register("TEST_COLORED_NEW", "\033[38;2;1;2;3m")
        self.assertIs(Palette.TEST_COLORED_NEW, member)
        self.assertEqual(member.colorize("x"), f"\033[38;2;1;2;3mx{ENDC}")

    def test_register_existing_code_creates_alias(self):
        alias = Palette.register("TEST_COLORED_GREEN_ALIAS", Palette.GREEN.value)
        self.assertIs(alias, Palette.GREEN)
        self.assertIs(Palette.TEST_COLORED_GREEN_ALIAS, Palette.GREEN)

    def test_register_duplicate_name_rejected(self):
        with self.assertRaisesRegex(ValueError, "already registered"):
            Palette.register("RED", "\033[0m")


class TestStyleit(unittest.TestCase):

    def test_palette_member_with_flags(self):
        self.assertEqual(
            Styleit(Palette.GREEN, B=True, U=True) >> "t",
            f"\033[1m\033[4m\033[32mt{ENDC}",
        )

    def test_raw_codes_for_foreground_and_background(self):
        self.assertEqual(Styleit("\033[35m", bg_color="\033[44m") >> "t", f"\033[35m\033[44mt{ENDC}")

    def test_background_palette_member(self):
        self.assertEqual(Styleit(Palette.RED, bg_color=Palette.BG_WHITE) >> "t", f"\033[31m\033[47mt{ENDC}")

    def test_all_boolean_flags(self):
        style = Styleit(Palette.RED, B=True, U=True, I=True, dim=True, blink=True,
                        reverse=True, hidden=True, strikethrough=True)
        for effect in ("BOLD", "UNDERLINE", "ITALIC", "DIM", "BLINK", "REVERSE", "HIDDEN", "STRIKETHROUGH"):
            self.assertIn(Effects[effect].value, style.effects)

    def test_extra_effects_by_member_name_and_raw_code(self):
        style = Styleit(Palette.RED, effects=[Effects.OVERLINE, Palette.BOLD, "ITALIC", "\033[99m"])
        self.assertEqual(
            style.effects,
            Effects.OVERLINE.value + Palette.BOLD.value + Effects.ITALIC.value + "\033[99m",
        )


class TestCprint(unittest.TestCase):

    def test_plain_print_on_discard(self):
        buf = io.StringIO()
        printer = cprint("a", "b", sep="-", file=buf)
        self.assertEqual(buf.getvalue(), "")  # deferred until the object is discarded
        del printer
        self.assertEqual(buf.getvalue(), "a-b\n")

    def test_style_prints_once(self):
        buf = io.StringIO()
        printer = cprint("x", end="", file=buf).style(color=Palette.RED, B=True)
        del printer
        self.assertEqual(buf.getvalue(), f"\033[1m\033[31mx{ENDC}")

    def test_style_resolves_names_and_raw_codes(self):
        buf = io.StringIO()
        cprint("x", end="", file=buf).style(
            color="BLUE",                 # Palette member name
            bg_color="\033[48;5;1m",      # raw code
            effects=["UNDERLINE", Effects.DIM, None],
        )
        self.assertEqual(
            buf.getvalue(),
            Effects.UNDERLINE.value + Effects.DIM.value + Palette.BLUE.value + "\033[48;5;1m" + "x" + ENDC,
        )

    def test_every_effect_name_resolves(self):
        # Palette is built from all Effects members, so effect names resolve through it.
        for effect in Effects:
            self.assertEqual(cprint._code(effect.name), effect.value)

    def test_all_style_flags(self):
        buf = io.StringIO()
        cprint("x", end="", file=buf).style(
            B=True, U=True, I=True, dim=True, blink=True, rapid_blink=True, reverse=True,
            hidden=True, strikethrough=True, double_underline=True, overline=True,
            framed=True, encircled=True,
        )
        for effect in ("BOLD", "UNDERLINE", "ITALIC", "DIM", "BLINK", "RAPID_BLINK", "REVERSE", "HIDDEN",
                       "STRIKETHROUGH", "DOUBLE_UNDERLINE", "OVERLINE", "FRAMED", "ENCIRCLED"):
            self.assertIn(Effects[effect].value, buf.getvalue())


class TestMain(unittest.TestCase):

    def test_demo_mode(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(colored.main(["--mode", "demo"]), 0)
        text = out.getvalue()
        self.assertIn("This text will be green", text)
        self.assertIn("Mixed effects", text)
        self.assertIn("CUSTOM_COLOR", Palette.__members__)

    def test_doctest_mode_tests_this_module(self):
        fake = mock.Mock(attempted=7, failed=0)
        out = io.StringIO()
        with mock.patch("doctest.testmod", return_value=fake) as testmod, contextlib.redirect_stdout(out):
            self.assertEqual(colored.main(["--mode", "doctest", "--verbose"]), 0)
        testmod.assert_called_once_with(colored, verbose=True)
        self.assertIn("doctests: 7 run, 0 failed", out.getvalue())

    def test_doctest_mode_returns_failure_count(self):
        fake = mock.Mock(attempted=7, failed=2)
        with mock.patch("doctest.testmod", return_value=fake), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(colored.main(["-m", "doctest"]), 2)


if __name__ == "__main__":
    unittest.main()
