# -*- coding: utf-8 -*-
from enum import IntFlag
from functools import singledispatchmethod
import sys


class CellFlags(IntFlag):
    NONE = 0x0
    Wide = 0x1
    Trail = 0x2


class CellChar:
    __slots__ = ('_text', '_text_length', '_flags')

    def __init__(self):
        self._text: list[str] = []
        self._text_length = 0
        self._flags = CellFlags.NONE

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, CellChar):
            return NotImplemented
        return self._flags == other._flags and self.get_text() == other.get_text()

    def copy(self) -> 'CellChar':
        ch = CellChar()
        ch._text = self._text[:]
        ch._text_length = self._text_length
        ch._flags = self._flags
        return ch

    def move_char(self, ch: str):
        # New content: the cell is no longer part of an earlier wide character
        self._flags = CellFlags.NONE
        if not ch:
            self._text = []
            self._text_length = 0
        else:
            # Store the entire string to support combining characters
            self._text = list(ch)
            self._text_length = len(ch)

    @singledispatchmethod
    def move_multi_byte_char(self, mbc: int, wide: bool = False):
        pass

    @move_multi_byte_char.register
    def _(self, mbc: str, wide: bool = False):
        if 0 < len(mbc) <= 4:
            self._flags |= -int(wide) & CellFlags.Wide
            for i in range(len(mbc)):
                self._text[i] = mbc[i]

    @move_multi_byte_char.register
    def _(self, mbc: int, wide: bool = False):
        self._text = mbc.to_bytes(4)
        self._flags = -int(wide) & CellFlags.Wide

        if sys.byteorder == 'little':
            self._textLength = 1 + (((mbc & 0xFF0000) != 0) + ((mbc & 0xFF00) != 0) + ((mbc & 0xFF) != 0))
        else:
            self._textLength = 1 + (((mbc & 0xFF00) != 0) + ((mbc & 0xFF0000) != 0) + ((mbc & 0xFF000000) != 0))

    def move_wide_char_trail(self):
        self._flags = CellFlags.Trail
        self._text = []
        self._text_length = 0

    def is_wide(self) -> bool:
        return bool(self._flags & CellFlags.Wide)

    def is_wide_char_trail(self) -> bool:
        return bool(self._flags & CellFlags.Trail)

    def append_zero_width_char(self, mbc: str):
        """
        Add a combining mark to the character in the cell, keeping its flags.
        """
        text = self.get_char() + mbc
        self._text = list(text)
        self._text_length = len(text)

    def get_text(self) -> str:
        return ''.join(self._text[: self._text_length])

    def get_char(self) -> str:
        """
        Get the character representation of this cell.
        """
        if self._text_length == 0:
            return ' '  # Empty cell shows as space
        return self.get_text()

    def size(self) -> int:
        return max(self._text_length, 1)

    def __getitem__(self, item):
        return self._text[item]
