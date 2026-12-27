# -*- coding: utf-8 -*-
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from vindauga.constants.option_flags import ofSelectable
from vindauga.constants.state_flags import sfActive, sfFocused, sfModal
from vindauga.types.group import Group
from vindauga.types.rect import Rect
from vindauga.types.screen import Screen
from vindauga.types.view import View
from vindauga.widgets.window import Window


class Test_WindowFocus(TestCase):
    """
    The window at the front of a desktop is the active one
    """

    def setUp(self):
        screen = SimpleNamespace(screenWidth=80, screenHeight=25, screenBuffer=[], screenMode=3,
                                 makeBeep=lambda: None, refresh=lambda: None)
        patcher = patch.object(Screen, 'screen', screen)
        patcher.start()
        self.addCleanup(patcher.stop)

        self.desktop = Group(Rect(0, 0, 80, 25))
        self.desktop.state |= sfActive | sfFocused
        self.desktop.insert(View(Rect(0, 0, 80, 25)))  # The background

    def addWindow(self, number: int) -> Window:
        window = Window(Rect(number, number, 40 + number, 10 + number), str(number), number)
        self.desktop.insert(window)
        return window

    def assertActive(self, window: Window, *others: Window):
        self.assertIs(self.desktop.current, window)
        self.assertTrue(window.state & sfActive)
        for other in others:
            self.assertFalse(other.state & sfActive)

    def test_new_window_is_active(self):
        first = self.addWindow(1)
        second = self.addWindow(2)
        self.assertActive(second, first)

    def test_selecting_a_window_activates_it(self):
        first = self.addWindow(1)
        second = self.addWindow(2)
        first.select()
        self.assertActive(first, second)
        second.select()
        self.assertActive(second, first)

    def test_next_window(self):
        windows = [self.addWindow(i) for i in range(1, 4)]
        before = self.desktop.current
        self.desktop.selectNext(False)
        current = self.desktop.current
        self.assertIsNot(current, before)
        self.assertActive(current, *(w for w in windows if w is not current))

    def test_modal_view_keeps_focus(self):
        self.addWindow(1)
        dialog = self.addWindow(2)
        dialog.state |= sfModal
        self.addWindow(3)
        self.assertIs(self.desktop.current, dialog)

    def test_other_views_do_not_take_focus(self):
        group = Group(Rect(0, 0, 40, 10))
        group.state |= sfActive | sfFocused
        views = [View(Rect(0, i, 5, i + 1)) for i in range(3)]
        for view in views:
            view.options |= ofSelectable
            group.insert(view)
        self.assertIs(group.current, views[0])
