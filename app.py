from __future__ import annotations

import sys
import ctypes
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from services.design_library import DesignLibrary
from services.printer_manager import PrinterManager
from services.queue_manager import QueueManager
from services.settings_manager import SettingsManager
from ui.main_window import MainWindow


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    data_dir = base_dir / "data"

    settings_manager = SettingsManager(data_dir / "app_settings.json")
    settings = settings_manager.load()

    design_library = DesignLibrary(data_dir / "designs")
    queue_manager = QueueManager()
    printer_manager = PrinterManager(settings)

    # Windows taskbar identity
    app_id = "tyler.pancakeprinter.app.1"
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except Exception:
        pass

    app = QApplication(sys.argv)
    app.setApplicationName("Pancake Printer")

    icon_path = base_dir / "assets" / "icons" / "pancake.ico"
    if icon_path.exists():
        icon = QIcon(str(icon_path))
        app.setWindowIcon(icon)
    else:
        icon = None

    qss_path = base_dir / "assets" / "styles" / "theme.qss"
    if qss_path.exists():
        with open(qss_path, "r", encoding="utf-8") as f:
            app.setStyleSheet(f.read())

    window = MainWindow(
        design_library=design_library,
        queue_manager=queue_manager,
        printer_manager=printer_manager,
        settings_manager=settings_manager,
    )

    if icon is not None:
        window.setWindowIcon(icon)

    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()