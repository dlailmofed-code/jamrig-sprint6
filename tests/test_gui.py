import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import QApplication

from app.gui import MainWindow, configure_bundled_ffmpeg


def test_bundled_ffmpeg_folder_is_added_to_path(tmp_path, monkeypatch):
    bundled_bin = tmp_path / "ffmpeg" / "bin"
    bundled_bin.mkdir(parents=True)
    monkeypatch.setenv("PATH", "original-path")

    assert configure_bundled_ffmpeg(tmp_path) == bundled_bin
    assert str(bundled_bin) in os.environ["PATH"].split(os.pathsep)


def test_gui_starts_in_arabic_and_switches_language():
    settings = QSettings("AutoCutAI", "AutoCutAIStudio")
    old_language = settings.value("language")
    settings.setValue("language", "ar")
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    assert window.language == "ar"
    assert window.layoutDirection() == Qt.LayoutDirection.RightToLeft
    assert window.run_button.text() == "ابدأ المعالجة"
    assert window.vision_model_edit.text() == "qwen3-vl:4b"
    assert window.vision_url_edit.text() == "http://127.0.0.1:11434"
    assert window.vision_url_edit.isReadOnly()
    window.show()
    app.processEvents()
    assert not window.isHidden()

    window._toggle_language()
    assert window.language == "en"
    assert window.layoutDirection() == Qt.LayoutDirection.LeftToRight
    assert window.run_button.text() == "Start processing"
    window.close()
    app.processEvents()
    if old_language is None:
        settings.remove("language")
    else:
        settings.setValue("language", old_language)
