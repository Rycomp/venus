"""Headless UI construction smoke test for GitHub Actions."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication
from venus.core.context import AppContext
from venus.core.history import History
from venus.core.monitor import NetworkMonitor
from venus.core.netservice import NetInfoService
from venus.core.session import SessionManager
from venus.core.settings import Settings
from venus.ui.main_window import MainWindow

app = QApplication([])
settings = Settings()
history = History()
monitor = NetworkMonitor(settings, history)
netservice = NetInfoService(monitor)
session = SessionManager(settings, monitor, history)
context = AppContext(settings, history, monitor, netservice, session)
window = MainWindow(context)
assert window.pages.count() == 7, "Expected seven application pages"\nassert window.hotspot_button is not None, "Hotspot settings button was not created"
assert window.loss_card is not None, "Packet-loss metric card was not created"
window.close()
print("Venus UI smoke test passed.")
