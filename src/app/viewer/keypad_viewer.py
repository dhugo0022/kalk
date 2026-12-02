from PySide6.QtCore import *
from PySide6.QtWidgets import *

class KeypadViewer(QFrame):
    """
    Class used to display a keyboard like a real scientific calculator
    """

    def __init__(self, parent = None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setStyleSheet("background-color: red;")
        
    def keyPressEvent(self, event):
        key = event.key()
        return super().keyPressEvent(event)