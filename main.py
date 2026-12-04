"""Venus application entry point."""
from __future__ import annotations

import logging
import sys
import traceback


def main() -> int:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QFont
    from PySide6.QtNetwork import QLocalServer, QLocalSocket
    from PySide6.QtWidgets import QApplication, QMessageBox

    from venus.constants import APP_NAME, SINGLE_INSTANCE_KEY, setup_logging
    setup_logging()
    log = logging.getLogger("venus")

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)

    # Only one Venus at a time: ask the running one to show itself.
    probe = QLocalSocket()
    probe.connectToServer(SINGLE_INSTANCE_KEY)
    if probe.waitForConnected(300):
        probe.write(b"show")
        probe.waitForBytesWritten(300)
        return 0
    QLocalServer.removeServer(SINGLE_INSTANCE_KEY)
    server = QLocalServer()
    server.listen(SINGLE_INSTANCE_KEY)

    def excepthook(kind, value, tb):
        log.error("Unhandled exception: %s", "".join(traceback.format_exception(kind, value, tb)))
    sys.excepthook = excepthook

    try:
        from venus.core import tasks
        from venus.core.context import AppContext
        from venus.core.history import History
        from venus.core.monitor import NetworkMonitor
        from venus.core.netservice import NetInfoService
        from venus.core.session import SessionManager
        from venus.core.settings import Settings
        from venus.ui.icons import app_icon
        from venus.ui.main_window import MainWindow, apply_theme

        tasks.init()
        font = QFont()
        font.setFamilies(["Segoe UI Variable Text", "Segoe UI", "SF Pro Text", "Inter", "Helvetica Neue", "Arial"])
        font.setPixelSize(13)
        font.setStyleStrategy(QFont.PreferAntialias)
        app.setFont(font)
        app.setWindowIcon(app_icon())

        settings, history = Settings(), History()
        monitor = NetworkMonitor(settings, history)
        netservice = NetInfoService(monitor)
        session = SessionManager(settings, monitor, history)
        ctx = AppContext(settings, history, monitor, netservice, session)

        apply_theme(settings.get("theme"))
        try:
            app.styleHints().colorSchemeChanged.connect(
                lambda *_: apply_theme("system") if settings.get("theme") == "system" else None)
        except Exception:
            pass

        window = MainWindow(ctx)
        ctx.window = window
        server.newConnection.connect(lambda: (server.nextPendingConnection(), window.bring_to_front()))
        monitor.start()
        netservice.start()
        if "--minimized" in sys.argv and settings.get("minimize_to_tray") and window.tray.available:
            pass  # stay in the tray
        else:
            window.show()
        code = app.exec()
        monitor.stop()
        return code
    except Exception:
        log.exception("Venus failed to start")
        QMessageBox.critical(None, "Venus", "Venus could not start.\n\n" + traceback.format_exc(limit=3))
        return 1


if __name__ == "__main__":
    sys.exit(main())
