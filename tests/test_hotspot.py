from venus.core import hotspot


def test_hotspot_settings_opens_windows_mobile_hotspot(monkeypatch):
    opened = []
    monkeypatch.setattr(hotspot.sys, "platform", "win32")
    monkeypatch.setattr(hotspot.os, "startfile", lambda target: opened.append(target), raising=False)

    ok, message = hotspot.open_mobile_hotspot_settings()

    assert ok is True
    assert opened == ["ms-settings:network-mobilehotspot"]
    assert "settings opened" in message.lower()


def test_hotspot_settings_reports_non_windows(monkeypatch):
    monkeypatch.setattr(hotspot.sys, "platform", "linux")

    ok, message = hotspot.open_mobile_hotspot_settings()

    assert ok is False
    assert "only on windows" in message.lower()
