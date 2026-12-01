from engine.quality import check_outputs


def test_silent_video_is_valid_when_pipeline_does_not_require_audio(tmp_path, monkeypatch):
    video = tmp_path / "silent.mp4"
    video.write_bytes(b"fixture")
    monkeypatch.setattr(
        "engine.quality._probe",
        lambda _path: {
            "streams": [{"codec_type": "video", "width": 640, "height": 360}],
            "format": {"duration": "12.5"},
        },
    )

    result = check_outputs({"full_original": str(video)}, {"full_original": (640, 360)}, require_audio=False)

    assert result["ok"] is True
    assert result["outputs"]["full_original"]["has_audio"] is False
    assert result["outputs"]["full_original"]["ok"] is True


def test_audio_is_still_required_by_default(tmp_path, monkeypatch):
    video = tmp_path / "silent.mp4"
    video.write_bytes(b"fixture")
    monkeypatch.setattr(
        "engine.quality._probe",
        lambda _path: {
            "streams": [{"codec_type": "video", "width": 640, "height": 360}],
            "format": {"duration": "12.5"},
        },
    )

    result = check_outputs({"output": str(video)})

    assert result["ok"] is False
    assert "missing_audio_stream" in result["outputs"]["output"]["errors"]
