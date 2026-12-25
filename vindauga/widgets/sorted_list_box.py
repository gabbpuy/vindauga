# -*- coding: utf-8 -*-
import logging

from vindauga.constants.command_codes import cmReleasedFocus
from vindauga.constants.event_codes import evBroadcast, evKeyDown
from vindauga.constants.keys import kbBackSpace
from vindauga.events.event import Event
from vindauga.types.collections.collection import Collection
from vindauga.types.rect import Rect

from .list_box import ListBox
from .scroll_bar import ScrollBar


logger = logging.getLogger(__name__)


def _equal(s1, s2, count):
    return s1[:count].upper() == s2[:count].upper()


class SortedListBox(ListBox):

    name = 'SortedListBox'

    def __init__(self, bounds: Rect, numCols: int, scrollBar: ScrollBar = None):
        super().__init__(bounds, numCols, scrollBar)
        self.__searchPos = -1

        self.showCursor()
        self.setCursor(1, 0)

    def newList(self, collection: Collection):
        super().newList(collection)
        self._items.sort()
        self.__searchPos = -1

    def handleEvent(self, event: Event):
        oldValue = self.focused

        super().handleEvent(event)

        if oldValue != self.focused or (event.what == evBroadcast and event.message.command == cmReleasedFocus):
            self.__searchPos = -1

        if event.what == evKeyDown:
            char = event.keyDown.typed
            if char >= ' ' or event.keyDown.keyCode == kbBackSpace:
                value = self.focused

                curString = ''

                if value < self._range:
                    curString = self.getText(value, 255)

                oldPos = self.__searchPos

                if event.keyDown.keyCode == kbBackSpace:
                    if self.__searchPos == -1:
                        return
                    self.__searchPos -= 1
                    curString = curString[:self.__searchPos + 1]

                elif char == '.' and '.' in curString:
                    # Skip ahead to the extension of the current item
                    self.__searchPos = curString.find('.')
                else:
                    self.__searchPos += 1
                    curString = curString[:self.__searchPos] + char

                value = self.__find(curString[:self.__searchPos + 1])

                if value < self._range:
                    if value != oldValue:
                        self.focusItem(value)
                        self.setCursor(self.cursor.x + self.__searchPos + 1, self.cursor.y)
                    else:
                        self.setCursor(self.cursor.x + (self.__searchPos - oldPos), self.cursor.y)
                else:
                    self.__searchPos = oldPos

                if self.__searchPos != oldPos or char.isalpha():
                    self.clearEvent(event)

    def __find(self, prefix: str) -> int:
        """
        Index of the first item, in the order shown, that starts with `prefix`,
        ignoring case. Returns the number of items if there is none.
        """
        for item in range(self._range):
            if _equal(prefix, self.getText(item, 255), len(prefix)):
                return item
        return self._range
