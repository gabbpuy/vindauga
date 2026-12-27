# -*- coding: utf-8 -*-
import logging
from typing import Optional

from vindauga.constants.command_codes import cmCancel, cmValid
from vindauga.constants.event_codes import evMouseDown, evMouseAuto, meDoubleClick, evMouseMove, evKeyDown
from vindauga.constants.keys import (kbLeft, kbRight, kbHome, kbEnd, kbBackSpace, kbDel, kbIns, kbCtrlY,
                                     kbEnter, kbTab, kbShiftHome, kbShiftLeft, kbShiftRight, kbShiftEnd)
from vindauga.constants.option_flags import ofSelectable, ofFirstClick
from vindauga.constants.state_flags import sfCursorVis, sfCursorIns, sfActive, sfSelected, sfFocused
from vindauga.constants.validation_constants import vtGetData, vtSetData, vsOK
from vindauga.events.event import Event
from vindauga.utilities.input.key_utils import ctrlToArrow
from vindauga.utilities.text.text import Text
from vindauga.types.draw_buffer import DrawBuffer
from vindauga.types.palette import Palette
from vindauga.types.records.data_record import DataRecord
from vindauga.types.rect import Rect
from vindauga.types.view import View
from vindauga.types.validation.validator import Validator

logger = logging.getLogger(__name__)


class State:
    def __init__(self):
        self.pos = 0
        self.firstPos = 0
        self.selStart = 0
        self.selEnd = 0
        self.anchor = -1
        self.data = []

    def update(self, other):
        self.pos = other.pos
        self.firstPos = other.firstPos
        self.selStart = other.selStart
        self.selEnd = other.selEnd
        self.anchor = other.anchor
        self.data = other.data[:]

    def deleteSelect(self):
        if self.selStart < self.selEnd:
            self.data = self.data[:self.selStart] + self.data[self.selEnd:]
            self.pos = self.selStart

    def adjustSelectBlock(self):
        if self.anchor < 0:
            self.selEnd = self.selStart = 0
        else:
            if self.pos < self.anchor:
                self.selStart = self.pos
                self.selEnd = self.anchor
            else:
                self.selStart = self.anchor
                self.selEnd = self.pos

    def selectAll(self, enable):
        self.selStart = 0
        if enable:
            self.pos = self.selEnd = len(self.data)
        else:
            self.pos = self.selEnd = 0

        self.firstPos = 0
        self.anchor = 0

    def __repr__(self):
        return (f'State: p: {self.pos}, 1: {self.firstPos}, s: {self.selStart}, e: {self.selEnd}, '
                f'a: {self.anchor} d:{len(self.data)}')


class InputLine(View):
    rightArrow = '►'
    leftArrow = '◄'
    cpInputLine = '\x13\x13\x14\x15'
    name = 'InputLine'

    def __init__(self, bounds: Rect, maxLen: int, validator: Optional[Validator] = None):
        super().__init__(bounds)

        self.maxLen = maxLen - 1
        self.current = State()
        self.old = State()

        self.validator = validator

        self.state |= sfCursorVis
        self.options |= ofSelectable | ofFirstClick

    def consumesData(self) -> bool:
        return True

    def dataSize(self) -> int:
        return self.maxLen

    def draw(self):
        b = DrawBuffer()

        if self.state & sfFocused:
            color = self.getColor(2)
        else:
            color = self.getColor(1)

        b.moveChar(0, ' ', color, self.size.x)

        end = self.__fit(self.current.firstPos, self.size.x - 2)
        buf = ''.join(self.current.data[self.current.firstPos:end])

        b.moveStr(1, buf, color)

        if self.__canScroll(1):
            b.moveChar(self.size.x - 1, self.rightArrow, self.getColor(4), 1)
        if self.__canScroll(-1):
            b.moveChar(0, self.leftArrow, self.getColor(4), 1)

        if self.state & sfSelected:
            left = self.__column(self.current.selStart)
            right = self.__column(self.current.selEnd)

            left = max(0, left)
            right = min(self.size.x - 2, right)
            if left < right:
                b.moveChar(left + 1, 0, self.getColor(3), right - left)

        self.writeLine(0, 0, self.size.x, self.size.y, b)
        self.setCursor(self.__column(self.current.pos) + 1, 0)

    def getData(self) -> DataRecord:
        rec = DataRecord()
        if not self.validator or not self.validator.transfer(''.join(self.current.data), rec, vtGetData):
            rec.value = ''.join(self.current.data)
        return rec

    def getDataString(self) -> str:
        return ''.join(self.current.data)

    def getPalette(self) -> Palette:
        palette = Palette(self.cpInputLine)
        return palette

    def handleEvent(self, event: Event):
        # Scancodes for numpad keys...
        numpad_keys = {kbShiftLeft, kbShiftRight, kbShiftHome, kbShiftEnd}
        super().handleEvent(event)

        if self.state & sfSelected:
            if event.what == evMouseDown:
                delta = self.__mouseDelta(event)
                if self.__canScroll(delta):
                    done = False
                    while not done:
                        self.current.firstPos += delta
                        self.drawView()
                        done = not self.mouseEvent(event, evMouseAuto)
                elif event.mouse.eventFlags & meDoubleClick:
                    self.selectAll(True)
                else:
                    self.current.anchor = self.__mousePos(event)
                    done = False
                    while not done:
                        if event.what == evMouseAuto:
                            delta = self.__mouseDelta(event)
                            if self.__canScroll(delta):
                                self.current.firstPos += delta

                        self.current.pos = self.__mousePos(event)
                        self.__adjustSelectBlock()
                        self.drawView()

                        done = not (self.mouseEvent(event, evMouseMove | evMouseAuto))
                self.clearEvent(event)
            elif event.what == evKeyDown:
                self.__saveState()
                oldKeyCode = event.keyDown.keyCode
                event.keyDown.keyCode = ctrlToArrow(event.keyDown.keyCode)
                if event.keyDown.keyCode in numpad_keys:
                    if self.current.anchor < 0:
                        self.current.anchor = self.current.pos
                else:
                    self.current.anchor = -1

                kc = event.keyDown.keyCode

                if kc in (kbLeft, kbShiftLeft):
                    if self.current.pos > 0:
                        self.current.pos -= 1
                elif kc in (kbRight, kbShiftRight):
                    if self.current.pos < len(self.current.data):
                        self.current.pos += 1
                elif kc in (kbHome, kbShiftHome):
                    self.current.pos = 0
                elif kc in (kbEnd, kbShiftEnd):
                    self.current.pos = len(self.current.data)
                elif kc == kbBackSpace:
                    if self.current.selStart < self.current.selEnd:
                        self.__deleteSelect()
                    elif self.current.pos > 0:
                        del self.current.data[self.current.pos - 1]
                        self.current.pos -= 1
                        if self.current.firstPos > 0:
                            self.current.firstPos -= 1
                elif kc == kbDel:
                    if self.current.selStart == self.current.selEnd:
                        if self.current.pos < len(self.current.data):
                            self.current.selStart = self.current.pos
                            self.current.selEnd = self.current.pos + 1
                    self.__deleteSelect()
                elif kc == kbIns:
                    self.setState(sfCursorIns, not (self.state & sfCursorIns))
                elif kc == kbCtrlY:
                    self.current.data = []
                    self.current.pos = 0
                elif kc in (kbEnter, kbTab):
                    return
                else:
                    char = event.keyDown.typed
                    if char >= ' ':
                        if not self.insertChar(char):
                            self.clearEvent(event)
                    else:
                        event.keyDown.keyCode = oldKeyCode
                        return

                self.__adjustSelectBlock()
                self.makeVisible()
                self.clearEvent(event)

    def insertChar(self, value: str) -> bool:
        if self.validator:
            if not self.validator.isValidInput(value, False):
                return False
        hadSelection = self.current.selStart < self.current.selEnd
        self.__deleteSelect()
        # In overwrite mode (the block cursor) a character replaces the one under it
        if self.state & sfCursorIns and not hadSelection and self.current.pos < len(self.current.data):
            del self.current.data[self.current.pos]

        if len(self.current.data) < self.maxLen:
            if self.current.firstPos > self.current.pos:
                self.current.firstPos = self.current.pos
            self.current.data.insert(self.current.pos, value)
            self.current.pos += 1
        return True

    def makeVisible(self):
        if self.current.firstPos > self.current.pos:
            self.current.firstPos = self.current.pos
        # Scroll right until the text before the cursor fits
        room = self.size.x - 2
        first = self.current.pos
        while first > self.current.firstPos:
            room -= self._columns(first - 1, first)
            if room < 0:
                self.current.firstPos = first
                break
            first -= 1
        self.drawView()

    def selectAll(self, enable: bool):
        self.current.selectAll(enable)
        self.makeVisible()

    def setData(self, rec):
        if isinstance(rec, DataRecord):
            # As returned by getData()
            rec = rec.value

        if not self.validator or not self.validator.transfer(self.current.data, rec, vtSetData):
            if isinstance(rec, str):
                self.current.data = list(rec)
            else:
                self.current.data = rec or []

        self.selectAll(True)

    def setState(self, state: int, enable: bool):
        super().setState(state, enable)
        if state == sfSelected or (state == sfActive and (self.state & sfSelected)):
            self.selectAll(enable)

    def setValidator(self, validator: Validator):
        self.validator = validator

    def valid(self, command: int) -> bool:
        if self.validator:
            if command == cmValid:
                return self.validator.status == vsOK
            elif command != cmCancel:
                if not self.validator.validate(''.join(self.current.data)):
                    self.select()
                    return False
        return True

    def __canScroll(self, delta: int) -> bool:
        if delta < 0:
            return self.current.firstPos > 0

        if delta > 0:
            return self._columns(self.current.firstPos, len(self.current.data)) > self.size.x - 2
        return False

    def __mouseDelta(self, event: Event) -> int:
        mouse = self.makeLocal(event.mouse.where)

        if mouse.x <= 0:
            return -1

        if mouse.x >= self.size.x - 1:
            return 1
        return 0

    def __mousePos(self, event: Event) -> int:
        mouse = self.makeLocal(event.mouse.where)

        mouse.x = max(mouse.x, 1)
        return self.__fit(self.current.firstPos, mouse.x - 1)

    def _columns(self, start: int, end: int) -> int:
        """
        Screen columns taken by the characters from `start` up to `end`
        """
        return sum(Text.columns(char) for char in self.current.data[start:end])

    def __column(self, index: int) -> int:
        """
        Column of `index` relative to the first character shown
        """
        first = self.current.firstPos
        if index < first:
            return -self._columns(index, first)
        return self._columns(first, index)

    def __fit(self, start: int, columns: int) -> int:
        """
        Index after the last character that fits in `columns`, counting from `start`
        """
        end = start
        while end < len(self.current.data):
            columns -= self._columns(end, end + 1)
            if columns < 0:
                break
            end += 1
        return end

    def __deleteSelect(self):
        self.current.deleteSelect()

    def __adjustSelectBlock(self):
        self.current.adjustSelectBlock()

    def __saveState(self):
        if self.validator:
            self.old.update(self.current)

    def __restoreState(self):
        if self.validator:
            self.current.update(self.old)
