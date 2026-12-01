import sys

import PySide6.QtCore as QtCore
from PySide6.QtCore import *
from PySide6.QtGui import *
from PySide6.QtWidgets import *

from resources import DefaultFontFamily
from app.viewer.keypad_viewer import KeypadViewer
from app.viewer.equation_painter import EquationView

class AppMainWindow(QMainWindow):
    def __init__(self):
        QMainWindow.__init__(self, None)
        self.set_screen_constraints()
        
        self.setupWidgets()

    def set_screen_constraints(self):
        display_geometry = QApplication.primaryScreen().geometry()
        display_center = display_geometry.center()
        
        w = int(display_geometry.width() * 0.25)
        h = int(display_geometry.height() * 0.70)
        self.setFixedSize(w, h)
        
        frame_geometry = self.frameGeometry()
        frame_geometry.moveCenter(display_center)
        self.move(frame_geometry.topLeft())

    def setupWidgets(self):
        self.eq_view = EquationView(self)

        self.setCentralWidget(self.eq_view)



def run_application():
    app = QApplication()
    app.setApplicationName("Kalk")
    app.setApplicationDisplayName("Kalk")

    # Importa as fontes
    DefaultFontFamily.register_all()

    # Adiciona suporte para modo escuro
    app.setStyle("Fusion")

    win = AppMainWindow()
    win.show()
    
    sys.exit(app.exec()) # Sai do bloco de execução e passa o código status de saída (0 = sucesso, etc) da aplicação para o sistema