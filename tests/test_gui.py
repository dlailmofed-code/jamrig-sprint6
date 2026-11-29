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


def test_gui_exposes_caption_and_dubbing_language_choices():
    settings = QSettings("AutoCutAI", "AutoCutAIStudio")
    old_caption = settings.value("caption_language")
    old_dub = settings.value("dub_language")
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    assert [window.caption_combo.itemData(i) for i in range(window.caption_combo.count())] == [
        "source", "ar", "en", "bilingual"
    ]
    assert [window.dub_combo.itemData(i) for i in range(window.dub_combo.count())] == [
        "none", "ar", "en"
    ]
    window.caption_combo.setCurrentIndex(1)
    assert window.transcribe_check.isChecked()
    assert window.caption_combo.currentText() == "ترجمة عربية"
    window.close()
    app.processEvents()
    if old_caption is None:
        settings.remove("caption_language")
    else:
        settings.setValue("caption_language", old_caption)
    if old_dub is None:
        settings.remove("dub_language")
    else:
        settings.setValue("dub_language", old_dub)


def test_gui_exposes_audio_censor_sounds_and_enables_transcription():
    settings = QSettings("AutoCutAI", "AutoCutAIStudio")
    old_sound = settings.value("censor_sound")
    old_words = settings.value("censor_words")
    settings.setValue("censor_sound", "none")
    settings.remove("censor_words")
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    assert [window.censor_combo.itemData(i) for i in range(window.censor_combo.count())] == [
        "none", "duck", "beep", "mute"
    ]
    assert not window.censor_words_edit.isEnabled()
    assert "يا كلب" in window.censor_words_edit.text()
    window.censor_combo.setCurrentIndex(1)
    assert window.transcribe_check.isChecked()
    assert window.censor_words_edit.isEnabled()
    window.close()
    app.processEvents()
    if old_sound is None:
        settings.remove("censor_sound")
    else:
        settings.setValue("censor_sound", old_sound)
    if old_words is None:
        settings.remove("censor_words")
    else:
        settings.setValue("censor_words", old_words)
