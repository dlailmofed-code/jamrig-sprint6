from pathlib import Path

import engine.promo_render as promo_render
import engine.render as render


def test_subtitle_path_escaping_handles_windows_drive_arabic_spaces_and_apostrophes(monkeypatch, tmp_path):
    windows_path = Path("C:/مجلد تجريبي/it's a caption.srt")
    monkeypatch.setattr(Path, "resolve", lambda _self: windows_path)

    for helper in (render._escape_filter_path, promo_render._escape_filter_path):
        escaped = helper(tmp_path / "ignored.srt")
        assert escaped.startswith("C\\:/مجلد تجريبي/it\\'s a caption.srt")
        assert " " in escaped


def test_video_only_clean_render_does_not_apply_audio_filters(monkeypatch, tmp_path):
    commands = []
    monkeypatch.setattr(render, "_bin", lambda _name: "/usr/bin/ffmpeg")
    monkeypatch.setattr(render, "_run", lambda command: commands.append(command))

    result = render.render_without_silence(
        tmp_path / "silent.mp4", tmp_path / "clean.mp4", 2.0, [], has_audio=False,
    )

    assert result.name == "clean.mp4"
    assert len(commands) == 1
    assert "-an" in commands[0]
    assert "-filter_complex" not in commands[0]
