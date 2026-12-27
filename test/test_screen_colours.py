# -*- coding: utf-8 -*-
import unittest

from vindauga.utilities.colours.colour_attribute import ColourAttribute
from vindauga.utilities.colours.colour_rgb import ColourRGB
from vindauga.utilities.colours.desired_colour import DesiredColour
from vindauga.utilities.platform.ansi.attribute import TermAttribute
from vindauga.utilities.platform.ansi.conversions import convert_attributes
from vindauga.utilities.platform.ansi.quirks import TerminalQuirks
from vindauga.utilities.platform.ansi.termcap import TermCap
from vindauga.utilities.platform.ansi.termcap_colours import TermCapColours

DIRECT = TermCap(TermCapColours.Direct, TerminalQuirks.NONE)
INDEXED = TermCap(TermCapColours.Indexed256, TerminalQuirks.NONE)


def codes(attribute, termcap, last=None):
    return convert_attributes(attribute, last or TermAttribute(), termcap, '')


class TestScreenColours(unittest.TestCase):
    def test_standard_colours_are_exact_on_truecolor_terminals(self):
        # Bright yellow on blue
        out, _ = codes(0x1E, DIRECT)
        self.assertEqual('\x1b[38;2;255;255;85m\x1b[48;2;0;0;170m', out)

    def test_bios_order_is_kept(self):
        # Red on brown
        out, _ = codes(0x64, DIRECT)
        self.assertEqual('\x1b[38;2;170;0;0m\x1b[48;2;170;85;0m', out)

    def test_other_terminals_still_get_16_colour_codes(self):
        out, _ = codes(0x1E, INDEXED)
        self.assertEqual('\x1b[93;44m', out)

    def test_rgb_colours_are_not_black(self):
        colour = DesiredColour.from_rgb(ColourRGB(1, 2, 3))
        out, _ = codes(ColourAttribute.from_desired_colors(colour, colour), DIRECT)
        self.assertEqual('\x1b[38;2;1;2;3m\x1b[48;2;1;2;3m', out)

    def test_returning_to_the_default_colours_ends_the_sequence(self):
        default = ColourAttribute.from_desired_colors(DesiredColour(), DesiredColour())
        for termcap in (DIRECT, INDEXED):
            _, last = codes(0x1E, termcap)
            out, _ = codes(default, termcap, last)
            self.assertEqual('\x1b[39;49m', out)


if __name__ == '__main__':
    unittest.main()
