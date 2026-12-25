# -*- coding: utf-8 -*-
from __future__ import annotations
from vindauga.constants.event_codes import maxCharSize
from vindauga.constants.keys import kbPaste

from .char_scan_type import CharScanType


# Flags the key code of a character beyond Latin-1, so that its ordinal can't be
# mistaken for a scan code (U+011B would otherwise read as kbEsc)
WIDE_CHAR_KEY = 1 << 32


class KeyDownEvent:
    __slots__ = ('charScan', 'controlKeyState', '__keyCode', 'text', 'textLength')

    def __init__(self):
        self.charScan = CharScanType()
        self.controlKeyState = 0
        self.text = bytearray(maxCharSize)
        self.textLength = 0

    def update(self, other:KeyDownEvent):
        self.charScan = other.charScan
        self.controlKeyState = other.controlKeyState
        self.text = other.text
        self.textLength = other.textLength

    @classmethod
    def create(cls, char, modifier, text=None):
        c = cls()
        c.keyCode = char  # This will also set charScan via the setter
        c.controlKeyState = modifier
        if text:
            if isinstance(text, str):
                text = text.encode('utf-8')
            text_len = min(len(text), maxCharSize)
            c.text[:text_len] = text[:text_len]
            c.textLength = text_len
        return c

    @property
    def keyCode(self):
        char = ord(self.charScan.charCode)
        if char > 0xFF:
            return WIDE_CHAR_KEY | char << 8
        return int(self.charScan)

    @keyCode.setter
    def keyCode(self, value):
        # Also set charScan
        cs = self.charScan
        if isinstance(value, str):
            value = ord(value)
        if value & WIDE_CHAR_KEY:
            cs.charCode = chr((value >> 8) & 0x1FFFFF)
            cs.scanCode = 0
        else:
            cs.charCode = chr(value & 0xFF)
            cs.scanCode = (value >> 8) & 0xFF

    @property
    def typed(self) -> str:
        """
        The character typed or pasted, or NUL if there is none. Paste events
        carry it only in `text`, so that they can't set off shortcuts.
        """
        if self.controlKeyState & kbPaste:
            return self.getText()[:1] or '\x00'
        return self.charScan.charCode

    def getText(self) -> str:
        if self.textLength == 0:
            return ""
        return self.text[:self.textLength].decode('utf-8', errors='ignore')

    def __repr__(self):
        return f'<KeyEvent: {self.charScan}::{self.keyCode:x} control:{self.controlKeyState:x}>'
