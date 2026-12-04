"""Main Venus desktop interface."""
from __future__ import annotations
import socket
from PySide6.QtCore import Qt, QTimer, QObject, Signal, QRunnable, QThreadPool
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QFrame,
    QStackedWidget, QGridLayout, QComboBox, QLineEdit, QFileDialog, QMessageBox,
    QScrollArea, QSystemTrayIcon, QMenu, QApplication, QFormLayout, QCheckBox
)
from venus.ui.icons import app_icon
from venus.core.diagnostics import run_diagnostics as perform_diagnostics
from venus.core.hotspot import hotspot_capability_message, open_mobile_hotspot_settings

LIGHT = """
QMainWindow, QWidget { background:#f6f8fc; color:#172033; font-family:'Segoe UI'; font-size:13px; }
QFrame#Sidebar { background:#ffffff; border-right:1px solid #e8edf5; }
QFrame#Card { background:#ffffff; border:1px solid #e9edf4; border-radius:15px; }
QLabel#Muted { color:#7b879b; } QLabel#Metric { font-size:27px; font-weight:650; color:#172033; }
QLabel#Section { font-size:19px; font-weight:650; }
QPushButton { background:#f0f3f9; border:0; border-radius:9px; padding:10px 14px; text-align:left; }
QPushButton:hover { background:#e5eaf4; }
QPushButton#Primary { background:#635bdb; color:white; font-weight:600; }
QPushButton#Primary:hover { background:#5148c7; }
QPushButton#Nav { background:transparent; padding:12px; text-align:left; color:#657087; }
QPushButton#Nav:checked { background:#eeedff; color:#5148c7; font-weight:600; }
QLineEdit, QComboBox { background:white; border:1px solid #dfe5ef; border-radius:8px; padding:9px; }
"""
def apply_theme(theme: str = "light") -> None:
    app = QApplication.instance()
    if app: app.setStyleSheet(LIGHT)

class DiagnosticsSignals(QObject):
    finished = Signal(str)

class DiagnosticsWorker(QRunnable):
    def __init__(self, target: str, netservice) -> None:
        super().__init__()
        self.target, self.netservice = target, netservice
        self.signals = DiagnosticsSignals()

    def run(self) -> None:
        try:
            info = self.netservice.refresh()
            checks = perform_diagnostics(self.target)
            lines = [
                f"Device: {info['hostname']}",
                f"Adapter: {info['adapter']}",
                f"Local IP: {info['local_ip']}",
                f"Default gateway: {info['gateway']}",
                f"DNS server: {info['dns']}",
            ]
            lines.extend(f"{check.name}: {'PASS' if check.ok else 'FAIL'} — {check.detail}" for check in checks)
            self.signals.finished.emit("\n".join(lines))
        except Exception as exc:
            self.signals.finished.emit(f"Diagnostics could not complete: {exc}")

class MetricCard(QFrame):
    def __init__(self, title: str, value: str, detail: str = "") -> None:
        super().__init__()
        self.setObjectName("Card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18,16,18,16)
        t = QLabel(title); t.setObjectName("Muted")
        self.value = QLabel(value); self.value.setObjectName("Metric")
        self.detail = QLabel(detail); self.detail.setObjectName("Muted")
        layout.addWidget(t); layout.addWidget(self.value); layout.addWidget(self.detail)
    def set_value(self, value: str, detail: str | None = None) -> None:
        self.value.setText(value)
        if detail is not None: self.detail.setText(detail)

class MainWindow(QMainWindow):
    def __init__(self, ctx) -> None:
        super().__init__()
        self.ctx = ctx
        self.setWindowTitle("Venus")
        self.setWindowIcon(app_icon())
        self.resize(1120, 760)
        self.setMinimumSize(900, 620)
        self.pages = QStackedWidget()
        root = QWidget(); outer = QHBoxLayout(root); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
        side = QFrame(); side.setObjectName("Sidebar"); side.setFixedWidth(218)
        sl = QVBoxLayout(side); sl.setContentsMargins(16,24,16,18); sl.setSpacing(8)
        brand = QLabel("◉  VENUS"); brand.setStyleSheet("font-size:20px;font-weight:800;letter-spacing:2px;color:#5650c9;padding:8px;")
        sl.addWidget(brand); sl.addSpacing(20)
        self.nav_buttons = []
        for i, name in enumerate(["Overview","Network","Connections","Hotspot","Diagnostics","Settings","About"]):
            b = QPushButton(name); b.setObjectName("Nav"); b.setCheckable(True)
            b.clicked.connect(lambda checked=False, idx=i: self.navigate(idx))
            sl.addWidget(b); self.nav_buttons.append(b)
        sl.addStretch()
        sl.addWidget(QLabel("VENUS  •  PROTOTYPE 0.2", objectName="Muted"))
        outer.addWidget(side); outer.addWidget(self.pages,1)
        self.setCentralWidget(root)
        self._build_pages()
        self.navigate(0)
        self.tray = Tray(self)
        self.ctx.monitor.updated.connect(self.update_metrics)
        self.ctx.session.changed.connect(self.update_session)
        self.ctx.netservice.updated.connect(self.update_network)
        self.refresh_timer = QTimer(self); self.refresh_timer.timeout.connect(self.refresh_diagnostics)
        self.refresh_timer.start(15000)

    def _page(self, title: str, subtitle: str = ""):
        page = QWidget(); layout = QVBoxLayout(page); layout.setContentsMargins(30,26,30,26); layout.setSpacing(16)
        h = QLabel(title); h.setObjectName("Section"); layout.addWidget(h)
        if subtitle:
            s = QLabel(subtitle); s.setObjectName("Muted"); layout.addWidget(s)
        self.pages.addWidget(page)
        return page, layout

    def _card_grid(self, layout, cards):
        grid = QGridLayout(); grid.setSpacing(12)
        for i, card in enumerate(cards): grid.addWidget(card,0,i)
        layout.addLayout(grid)

    def _build_pages(self):
        page, l = self._page("Welcome to Venus", "A clear view of your connection, performance and authorised private-network session.")
        self.status_label = QLabel("●  Checking connection"); self.status_label.setStyleSheet("font-size:14px;font-weight:600;color:#6b7280;")
        l.addWidget(self.status_label)
        self.down_card = MetricCard("DOWNLOAD", "—", "Live adapter throughput")
        self.up_card = MetricCard("UPLOAD", "—", "Live adapter throughput")
        self.lat_card = MetricCard("LATENCY", "—", "Monitoring target")
        self.jitter_card = MetricCard("JITTER", "—", "Average variation")
        self.loss_card = MetricCard("PACKET LOSS", "—", "Rolling last 20 probes")
        self._card_grid(l,[self.down_card,self.up_card,self.lat_card,self.jitter_card,self.loss_card])
        card = QFrame(); card.setObjectName("Card"); cl = QVBoxLayout(card); cl.setContentsMargins(20,18,20,18)
        cl.addWidget(QLabel("Private network session", objectName="Section"))
        self.session_label = QLabel("Not connected"); self.session_label.setObjectName("Muted"); cl.addWidget(self.session_label)
        row = QHBoxLayout()
        self.connect_button = QPushButton("Start session"); self.connect_button.setObjectName("Primary"); self.connect_button.clicked.connect(self.toggle_session)
        row.addWidget(self.connect_button); row.addWidget(QLabel("Monitor-only mode does not encrypt or route your traffic."))
        cl.addLayout(row); l.addWidget(card)
        self.events_label = QLabel("Recent events will appear here."); self.events_label.setObjectName("Muted"); l.addWidget(self.events_label)
        l.addStretch()

        page, l = self._page("Network", "Live information from your computer's active network adapters.")
        self.network_values = {}
        for key, title in [("hostname","Device"),("adapter","Adapter"),("local_ip","Local IP"),("gateway","Default gateway"),("dns","DNS server")]:
            card = QFrame(); card.setObjectName("Card"); row = QHBoxLayout(card); row.setContentsMargins(18,12,18,12)
            lab = QLabel(title); lab.setObjectName("Muted"); val = QLabel("Collecting…"); val.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            row.addWidget(lab); row.addStretch(); row.addWidget(val); l.addWidget(card); self.network_values[key] = val
        l.addStretch()

        page, l = self._page("Connections", "Choose how Venus should manage a session. A tunnel requires a server profile you are authorised to use.")
        card = QFrame(); card.setObjectName("Card"); form = QFormLayout(card); form.setContentsMargins(20,20,20,20)
        self.provider_combo = QComboBox(); self.provider_combo.addItem("Monitor only (no tunnel)", "monitor"); self.provider_combo.addItem("WireGuard (authorised profile)", "wireguard")
        current = self.ctx.settings.get("tunnel_provider","monitor")
        self.provider_combo.setCurrentIndex(max(0,self.provider_combo.findData(current)))
        form.addRow("Provider",self.provider_combo)
        pathrow = QHBoxLayout(); self.profile_edit = QLineEdit(self.ctx.settings.get("wireguard_config","")); self.profile_edit.setPlaceholderText("Select your .conf profile")
        browse = QPushButton("Browse…"); browse.clicked.connect(self.choose_profile); pathrow.addWidget(self.profile_edit); pathrow.addWidget(browse)
        form.addRow("WireGuard profile",pathrow)
        save = QPushButton("Save connection settings"); save.setObjectName("Primary"); save.clicked.connect(self.save_connection_settings); form.addRow("",save)
        l.addWidget(card)
        note = QLabel("WireGuard for Windows must be installed. Windows may request administrator approval to create a tunnel service. Only connect to servers you own or are authorised to access.")
        note.setWordWrap(True); note.setObjectName("Muted"); l.addWidget(note); l.addStretch()

        page, l = self._page("Wi-Fi Hotspot", "Share this PC's internet connection with nearby devices using Windows Mobile Hotspot.")
        card = QFrame(); card.setObjectName("Card"); hot = QVBoxLayout(card); hot.setContentsMargins(20,20,20,20)
        hot.addWidget(QLabel("Windows Mobile Hotspot", objectName="Section"))
        self.hotspot_status = QLabel(hotspot_capability_message())
        self.hotspot_status.setWordWrap(True); self.hotspot_status.setObjectName("Muted")
        hot.addWidget(self.hotspot_status)
        self.hotspot_button = QPushButton("Open Windows Hotspot Settings")
        self.hotspot_button.setObjectName("Primary")
        self.hotspot_button.clicked.connect(self.open_hotspot_settings)
        hot.addWidget(self.hotspot_button)
        l.addWidget(card)
        info = QFrame(); info.setObjectName("Card"); info_layout = QVBoxLayout(info)
        info_layout.setContentsMargins(20,16,20,16)
        info_layout.addWidget(QLabel("How to turn it on", objectName="Section"))
        steps = QLabel("1. Open Windows Hotspot Settings above.\\n2. Choose the internet connection to share.\\n3. Set 'Share over' to Wi-Fi.\\n4. Turn on Mobile hotspot.\\n5. Connect your other devices using the network name and password shown by Windows.")
        steps.setWordWrap(True); info_layout.addWidget(steps)
        l.addWidget(info)
        warning = QLabel("Windows creates and broadcasts the local Wi-Fi network. Venus does not generate a Wi-Fi signal itself, store your hotspot password, or bypass adapter, administrator or network-policy restrictions. The cloud WireGuard network is separate from this local hotspot.")
        warning.setWordWrap(True); warning.setObjectName("Muted"); l.addWidget(warning)
        l.addStretch()

        page, l = self._page("Diagnostics", "Run basic connectivity checks. Tests are read-only and do not alter network settings.")
        self.diag_status = QLabel("Ready to run diagnostics."); self.diag_status.setObjectName("Muted"); l.addWidget(self.diag_status)
        self.diag_button = QPushButton("Run diagnostics"); self.diag_button.setObjectName("Primary"); self.diag_button.clicked.connect(self.run_diagnostics); l.addWidget(self.diag_button)
        self.diag_results = QLabel("Results will appear here."); self.diag_results.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse); self.diag_results.setWordWrap(True)
        box = QFrame(); box.setObjectName("Card"); bl = QVBoxLayout(box); bl.addWidget(self.diag_results); l.addWidget(box); l.addStretch()

        page, l = self._page("Settings", "Adjust local monitoring behaviour.")
        card = QFrame(); card.setObjectName("Card"); form = QFormLayout(card); form.setContentsMargins(20,20,20,20)
        self.interval_combo = QComboBox()
        for value in [1,2,5,10]: self.interval_combo.addItem(f"{value} seconds",value)
        self.interval_combo.setCurrentIndex(max(0,self.interval_combo.findData(self.ctx.settings.get("monitor_interval",2))))
        self.target_edit = QLineEdit(str(self.ctx.settings.get("latency_target","1.1.1.1")))
        self.tray_check = QCheckBox("Minimise to system tray when requested"); self.tray_check.setChecked(bool(self.ctx.settings.get("minimize_to_tray",False)))
        form.addRow("Monitoring interval",self.interval_combo); form.addRow("Latency target",self.target_edit); form.addRow("",self.tray_check)
        save = QPushButton("Save settings"); save.setObjectName("Primary"); save.clicked.connect(self.save_settings); form.addRow("",save)
        l.addWidget(card); l.addStretch()

        page, l = self._page("About Venus", "A desktop network monitor and authorised private-network client.")
        l.addWidget(QLabel("Venus 0.2.0")); l.addWidget(QLabel("Built with Python, PySide6 and psutil."))
        l.addWidget(QLabel("Venus does not bypass school, workplace or organisation network restrictions."))
        l.addWidget(QLabel("Local data is stored in %APPDATA%\\Venus.")); l.addStretch()

    def navigate(self, index: int):
        self.pages.setCurrentIndex(index)
        for i,b in enumerate(self.nav_buttons): b.setChecked(i==index)

    def update_metrics(self, data: dict):
        self.down_card.set_value(self.format_rate(data.get("download_bps",0)))
        self.up_card.set_value(self.format_rate(data.get("upload_bps",0)))
        self.lat_card.set_value(f'{data["latency_ms"]:.0f} ms' if data.get("latency_ms") is not None else "—")
        self.jitter_card.set_value(f'{data["jitter_ms"]:.1f} ms' if data.get("jitter_ms") is not None else "—")
        self.loss_card.set_value(f'{data.get("packet_loss", 0):.1f} %')
        online = data.get("online",False)
        self.status_label.setText("●  Internet reachable" if online else "●  No response from monitoring target")
        self.status_label.setStyleSheet("font-size:14px;font-weight:600;color:" + ("#159568" if online else "#c45b5b"))
        events = self.ctx.history.events[-3:]
        self.events_label.setText("Recent activity: " + ("  •  ".join(e["message"] for e in events) if events else "No interruptions recorded."))

    @staticmethod
    def format_rate(value: float) -> str:
        if value >= 1024*1024: return f"{value/1024/1024:.2f} MB/s"
        if value >= 1024: return f"{value/1024:.1f} KB/s"
        return f"{value:.0f} B/s"

    def update_session(self, state: dict):
        self.session_label.setText(state["message"] + ("\nTunnel active status is provider-reported; verify with WireGuard." if state["secure"] else ""))
        self.connect_button.setText("Stop session" if state["connected"] else "Start session")

    def toggle_session(self):
        state = self.ctx.session.disconnect() if self.ctx.session.state["connected"] else self.ctx.session.connect()
        self.update_session(state)

    def update_network(self, data: dict):
        for key, value in data.items():
            if key in self.network_values: self.network_values[key].setText(str(value))

    def open_hotspot_settings(self):
        ok, message = open_mobile_hotspot_settings()
        self.hotspot_status.setText(message)
        if not ok:
            QMessageBox.warning(self, "Venus Hotspot", message)

    def choose_profile(self):
        path, _ = QFileDialog.getOpenFileName(self,"Choose WireGuard profile","","WireGuard profile (*.conf)")
        if path: self.profile_edit.setText(path)

    def save_connection_settings(self):
        self.ctx.settings.set("tunnel_provider",self.provider_combo.currentData())
        self.ctx.settings.set("wireguard_config",self.profile_edit.text().strip())
        QMessageBox.information(self,"Venus","Connection settings saved.")

    def save_settings(self):
        self.ctx.settings.set("monitor_interval",self.interval_combo.currentData())
        self.ctx.settings.set("latency_target",self.target_edit.text().strip() or "1.1.1.1")
        self.ctx.settings.set("minimize_to_tray",self.tray_check.isChecked())
        self.ctx.monitor.timer.setInterval(int(self.ctx.settings.get("monitor_interval",2))*1000)
        QMessageBox.information(self,"Venus","Settings saved.")

    def run_diagnostics(self):
        self.diag_status.setText("Running checks in the background…")
        self.diag_button.setEnabled(False)
        worker = DiagnosticsWorker(str(self.ctx.settings.get("latency_target", "1.1.1.1")), self.ctx.netservice)
        worker.signals.finished.connect(self.finish_diagnostics)
        self._diagnostics_worker = worker
        QThreadPool.globalInstance().start(worker)

    def finish_diagnostics(self, result: str):
        self.diag_results.setText(result)
        self.diag_status.setText("Diagnostics completed. Failed tests can indicate a firewall or network policy.")
        self.diag_button.setEnabled(True)
        self._diagnostics_worker = None

    def refresh_diagnostics(self):
        pass

    def bring_to_front(self):
        self.showNormal(); self.raise_(); self.activateWindow()

    def closeEvent(self, event):
        if self.ctx.settings.get("minimize_to_tray",False) and self.tray.available:
            event.ignore(); self.hide()
        else:
            self.ctx.monitor.stop()
            event.accept()
            QApplication.quit()

class Tray:
    def __init__(self, window):
        self.window = window
        self.icon = QSystemTrayIcon(app_icon(), window)
        self.available = QSystemTrayIcon.isSystemTrayAvailable()
        if self.available:
            menu = QMenu()
            show = menu.addAction("Open Venus"); show.triggered.connect(window.bring_to_front)
            menu.addSeparator()
            quit_action = menu.addAction("Quit"); quit_action.triggered.connect(QApplication.quit)
            self.icon.setContextMenu(menu); self.icon.setToolTip("Venus"); self.icon.show()
            self.icon.activated.connect(lambda reason: window.bring_to_front() if reason == QSystemTrayIcon.ActivationReason.Trigger else None)
