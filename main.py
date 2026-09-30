import ctypes
from pathlib import Path
import sys

# Ensure project root is in sys.path even if launched from another CWD
project_root = Path(__file__).resolve().parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# Set Windows explicit AppUserModelID for reliable taskbar icon rendering
if sys.platform == "win32":
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "undertaker.thehunterprimal.editor"
        )
    except Exception:
        pass

from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication
from src.config import APP_ICON_PATH, resource_path
from src.ui.main_window import MainWindow
from src.utils.window_utils import enable_dark_title_bar, setup_dark_theme


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("theHunter: Primal Inventory Editor")
    app.setOrganizationName("PrimalTools")

    # Force dark theme, palette, stylesheet, and DWM titlebar filter globally
    setup_dark_theme(app)

    icon_path = resource_path("assets/icons/app_icon.ico")
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    window = MainWindow()
    window.show()
    enable_dark_title_bar(window)

    # Optional CLI flag for automated smoke testing of the packaged executable
    if "--smoke-test" in sys.argv:
        def _finish_smoke_test():
            import json
            from src.config import CAMPS_DB_PATH, ITEMS_DB_PATH, MAP_IMAGE_PATH
            from src.core.item_database import ItemDatabase

            app.processEvents()
            db = ItemDatabase()
            sample_icon = db.get_item_image_path(1005)
            result = {
                "frozen": getattr(sys, "frozen", False),
                "meipass": str(getattr(sys, "_MEIPASS", "")),
                "app_icon_loaded": not app.windowIcon().isNull(),
                "window_icon_loaded": not window.windowIcon().isNull(),
                "items_db_count": len(db.items),
                "sample_item_icon_exists": bool(sample_icon and sample_icon.exists()),
                "map_image_exists": MAP_IMAGE_PATH.exists(),
                "camps_loaded": len(window.map_view.camps),
                "status": "OK",
            }
            out_file = Path(sys.executable).resolve().parent / "smoke_test_result.json"
            try:
                out_file.write_text(json.dumps(result, indent=2), encoding="utf-8")
            except Exception:
                pass
            window.close()
            app.quit()

        QTimer.singleShot(800, _finish_smoke_test)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
