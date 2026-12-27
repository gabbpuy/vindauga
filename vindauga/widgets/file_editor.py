# -*- coding: utf-8 -*-
import logging
import os
from pathlib import Path
import shutil
from typing import Optional, Union, IO

from vindauga.constants.command_codes import *
from vindauga.constants.edit_command_codes import *
from vindauga.constants.event_codes import *
# BufferArray no longer needed - using strings for buffers now
from vindauga.types.rect import Rect
from vindauga.utilities.message import message
from vindauga.utilities.filesystem.path_utils import fexpand

from .editor import Editor
from .indicator import Indicator
from .scroll_bar import ScrollBar


logger = logging.getLogger(__name__)


class FileEditor(Editor):

    backupExt = '~'

    def __init__(self, bounds: Rect, hScrollBar: ScrollBar, vScrollBar: ScrollBar, indicator: Optional[Indicator],
                 filename: Optional[Union[str, Path]]):
        super().__init__(bounds, hScrollBar, vScrollBar, indicator, 0)

        # The editor holds '\n' line breaks; this is what saving writes
        self.lineEnding = os.linesep

        if not filename:
            self.fileName = ''
        else:
            self.fileName = fexpand(filename)

            if self.isValid:
                self.isValid = self.loadFile()

    def doneBuffer(self):
        self.buffer = None

    def handleEvent(self, event):
        super().handleEvent(event)

        what = event.what

        if what == evCommand:
            c = event.message.command
            if c == cmSave:
                self.save()
            elif c == cmSaveAs:
                self.saveAs()
            else:
                return
            self.clearEvent(event)

    def loadFile(self):
        try:
            with open(self.fileName, 'rt', encoding='utf-8', newline='') as f:
                content = f.read()
        except FileNotFoundError:
            # A new file
            self.setBufLen(0)
            return True
        except (OSError, UnicodeDecodeError):
            logger.exception('Load File')
            self.setBufLen(0)
            Editor.editorDialog(edReadError, self.fileName)
            return False

        crlf = content.count('\r\n')
        if crlf > content.count('\n') - crlf:
            self.lineEnding = '\r\n'
        elif '\n' in content:
            self.lineEnding = '\n'
        elif '\r' in content:
            self.lineEnding = '\r'

        # Read file content as string - matches new Editor string buffer
        self.buffer = content.replace('\r\n', '\n').replace('\r', '\n')
        self.setBufLen(len(self.buffer))
        return True

    def save(self):
        if not self.fileName:
            return self.saveAs()
        return self.saveFile()

    def saveAs(self):
        res = False

        result, data = Editor.editorDialog(edSaveAs, self.fileName)
        if result != cmCancel:
            self.fileName = fexpand(data) if data else ''
            message(self.owner, evBroadcast, cmUpdateTitle, None)
            res = self.saveFile()
            if self.isClipboard():
                self.fileName = ''
        return res


    def saveFile(self):
        gapEnd = self.curPtr + self.gapLen
        content = self.buffer[:self.curPtr] + self.buffer[gapEnd:gapEnd + self.bufLen - self.curPtr]
        if self.lineEnding != '\n':
            content = content.replace('\r\n', '\n').replace('\n', self.lineEnding)

        try:
            # Encode first: a failure here must not leave the file truncated
            data = content.encode('utf-8')
            if self.editorFlags & efBackupFiles and os.path.exists(self.fileName):
                backupName = f'{self.fileName}{self.backupExt}'
                if os.path.lexists(backupName):
                    os.unlink(backupName)
                # A copy, so that the file keeps its permissions and links
                shutil.copy2(self.fileName, backupName)

            with open(self.fileName, 'wb') as f:
                f.write(data)
        except (OSError, UnicodeError):
            logger.exception('saveFile')
            Editor.editorDialog(edCreateError, self.fileName)
            return False

        self.modified = False
        self.update(ufUpdate)
        return True

    def shutdown(self):
        self.setCmdState(cmSave, False)
        self.setCmdState(cmSaveAs, False)
        super().shutdown()

    def updateCommands(self):
        super().updateCommands()
        self.setCmdState(cmSave, True)
        self.setCmdState(cmSaveAs, True)

    def valid(self, command: int) -> bool:
        if command == cmValid:
            return self.isValid

        if self.modified:
            if not self.fileName:
                d = edSaveUntitled
            else:
                d = edSaveModify

            dd = Editor.editorDialog(d, self.fileName)
            if dd == cmYes:
                return self.save()
            elif dd == cmNo:
                self.modified = False
                return True
            elif dd == cmCancel:
                return False
        return True
