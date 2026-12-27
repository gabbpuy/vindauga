# -*- coding: utf-8 -*-
import os
import unittest
from unittest.mock import patch

from vindauga.types.rect import Rect
from vindauga.types.timer_queue import TimerQueue
from vindauga.utilities.colours.colour_attribute import ColourAttribute
from vindauga.utilities.colours.colour_rgb import ColourRGB
from vindauga.utilities.colours.desired_colour import DesiredColour
from vindauga.utilities.platform.ansi.attribute import TermAttribute
from vindauga.utilities.platform.ansi.conversions import convert_attributes
from vindauga.utilities.platform.ansi.quirks import TerminalQuirks
from vindauga.utilities.platform.ansi.termcap import TermCap
from vindauga.utilities.platform.ansi.termcap_colours import TermCapColours
from vindauga.widgets.list_box import ListBoxRec
from vindauga.widgets.multi_select_list_box import MultiSelectListBox


class Adapter:
    def get_colour_count(self):
        return 8


class TestColourSupport(unittest.TestCase):
    def colours(self, env: dict) -> TermCapColours:
        with patch.dict(os.environ, env, clear=True):
            return TermCap.get_display_capabilities(None, Adapter()).colours

    def test_truecolor_is_not_trusted_under_gnu_screen(self):
        env = {'COLORTERM': 'truecolor', 'TERM': 'screen'}
        self.assertEqual(TermCapColours.Direct, self.colours(env))
        self.assertEqual(TermCapColours.Indexed256, self.colours(dict(env, STY='1.tty')))

    def test_rgb_on_256_colour_terminals(self):
        colour = DesiredColour.from_rgb(ColourRGB(255, 135, 0))
        termcap = TermCap(TermCapColours.Indexed256, TerminalQuirks.NONE)
        out, _ = convert_attributes(ColourAttribute.from_desired_colors(colour, colour),
                                    TermAttribute(), termcap, '')
        self.assertEqual('\x1b[38;5;208m\x1b[48;5;208m', out)

    def test_to_rgb_keeps_bios_order(self):
        # Blue on brown
        fg, bg = ColourAttribute.from_bios(0x61).to_rgb()
        self.assertEqual((0, 0, 128), tuple(fg.as_rgb()))
        self.assertEqual((128, 128, 0), tuple(bg.as_rgb()))


class TestTimers(unittest.TestCase):
    def test_late_handling_does_not_move_later_times(self):
        now = [0]
        queue = TimerQueue(lambda: now[0])
        timer = queue.setTimer(1000, 1000)
        for late, expected in ((1300, 2000), (2000, 3000), (5500, 6000)):
            now[0] = late
            queue.collectExpiredTimers(lambda *_: None)
            self.assertEqual(expected, timer.expiresAt)


class TestMultiSelect(unittest.TestCase):
    def test_new_list_with_one_index_has_no_ticks(self):
        box = MultiSelectListBox(Rect(0, 0, 10, 5), 1, None)
        box.setData(ListBoxRec(['a', 'b', 'c'], (0, 2)))
        self.assertEqual({0, 2}, box.selectedItems)
        box.setData(ListBoxRec(['d', 'e', 'f'], 0))
        self.assertEqual(set(), box.selectedItems)


if __name__ == '__main__':
    unittest.main()
