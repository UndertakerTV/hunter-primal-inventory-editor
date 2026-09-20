from pathlib import Path
import sys

# Ensure project root is in sys.path even if launched from another CWD
project_root = Path(__file__).resolve().parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from PyQt6.QtWidgets import QApplication
from src.ui.main_window import MainWindow

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("theHunter: Primal Inventory Editor")
    app.setOrganizationName("PrimalTools")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())

if __name__ == "__main__":
    main()
