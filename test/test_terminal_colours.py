# -*- coding: utf-8 -*-
from unittest import TestCase
from unittest.mock import patch

import vindauga.terminal.terminal as terminal_module


class Test_TerminalColours(TestCase):
    """
    The terminal emulator's colour and style sequences
    """

    def render(self, data: str) -> list:
        """
        The colours, as BIOS values, of the first line after showing `data`
        """
        # No program is started, and nothing may be signalled
        with (patch.object(terminal_module.Terminal, 'executeCommand', lambda self: None),
              patch.object(terminal_module.atexit, 'register'),
              patch.object(terminal_module, 'kill', create=True)):
            terminal = terminal_module.Terminal(20, 3, 0, 'none')
            terminal.render(data)
        return [cell.attr.as_bios() for cell in terminal.cells[0]]

    def test_turning_styles_off(self):
        self.assertEqual(self.render('\x1b[1ma\x1b[22mb\x1b[5mc\x1b[25md')[:4], [0x0F, 0x07, 0x87, 0x07])

    def test_styles_leave_earlier_text_alone(self):
        self.assertEqual(self.render('a\x1b[1mb\x1b[5mc')[:3], [0x07, 0x0F, 0x8F])

    def test_default_colour_after_reset(self):
        self.assertEqual(self.render('\x1b[1m\x1b[0ma\x1b[5m\x1b[mb')[:2], [0x07, 0x07])

    def test_bright_colours_do_not_stick(self):
        # Bright red, then the default and a normal colour
        self.assertEqual(self.render('\x1b[91ma\x1b[39mb\x1b[91m\x1b[32mc')[:3], [0x0C, 0x07, 0x02])

    def test_bright_background_leaves_text_alone(self):
        self.assertEqual(self.render('\x1b[101ma\x1b[49mb')[:2], [0x47, 0x07])

    def test_colon_forms(self):
        # 256-colour, then RGB with and without a colour space, each with bold after it
        for red in ('38:5:196', '38:2::255:0:0', '38:2:255:0:0'):
            self.assertEqual(self.render(f'\x1b[{red};1mX')[0], 0x0C)
        self.assertEqual(self.render('\x1b[48:2::205:0:0mX')[0], 0x47)

    def test_colon_forms_that_are_not_supported_change_nothing(self):
        # An underline colour, and unfinished colours
        for code in ('58:2::1:2:3', '38:5', '38:2:1'):
            self.assertEqual(self.render(f'\x1b[31m\x1b[{code}mX')[0], 0x04)

    def test_underline_styles(self):
        self.assertEqual(self.render('\x1b[4:3ma\x1b[4:0mb')[:2], [0x0F, 0x07])

    def test_every_code_is_accepted(self):
        for code in range(110):
            self.render(f'\x1b[{code}mx\x1b[0my')
