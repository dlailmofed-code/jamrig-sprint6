import json
import shutil
import subprocess
import wave

import pytest

from engine.audio_censor import (
    DEFAULT_CENSOR_TERMS,
    find_censor_ranges,
    render_censored_source,
    synthesize_censor_sound,
)


def test_find_censor_ranges_matches_english_arabic_and_phrase_with_padding():
    transcript = [{
        "start": 0.0,
        "end": 3.0,
        "text": "Fuck! يا كلب",
        "words": [
            {"start": 0.5, "end": 0.72, "word": " Fuck!"},
            {"start": 1.4, "end": 1.53, "word": " يا"},
            {"start": 1.54, "end": 1.82, "word": " كلب"},
        ],
    }]
    ranges = find_censor_ranges(transcript, padding=0.05)
    assert len(ranges) == 2
    assert ranges[0] == pytest.approx((0.45, 0.77))
    assert ranges[1] == pytest.approx((1.35, 1.87))


def test_censor_match_normalizes_arabic_diacritics_and_masked_spelling():
    transcript = [{
        "start": 0.2,
        "end": 1.0,
        "text": "فَك f*ck",
        "words": [
            {"start": 0.25, "end": 0.45, "word": " فَك"},
            {"start": 0.6, "end": 0.8, "word": " f*ck"},
        ],
    }]
    ranges = find_censor_ranges(transcript, terms=["فك", "fuck"], padding=0)
    assert ranges == [(0.25, 0.45), (0.6, 0.8)]


def test_custom_censor_terms_replace_built_in_list_and_segment_fallback_works():
    transcript = [{"start": 1.0, "end": 2.0, "text": "hello there"}]
    assert find_censor_ranges(transcript, terms=["hello"], padding=0) == [(1.0, 2.0)]
    assert find_censor_ranges(transcript, terms=["يا كلب"], padding=0) == []
    assert "يا كلب" in DEFAULT_CENSOR_TERMS


def test_phrase_match_does_not_join_words_across_a_long_pause():
    transcript = [{
        "start": 0.0,
        "end": 4.0,
        "text": "يا ... كلب",
        "words": [
            {"start": 0.1, "end": 0.3, "word": " يا"},
            {"start": 2.5, "end": 2.9, "word": " كلب"},
        ],
    }]
    assert find_censor_ranges(transcript, terms=["يا كلب"], padding=0) == []


def test_censor_render_refuses_to_overwrite_the_source(tmp_path):
    source = tmp_path / "source.mp4"
    source.write_bytes(b"source")
    with pytest.raises(ValueError, match="source video is never overwritten"):
        render_censored_source(source, source, [(0.2, 0.4)], 1.0, "mute")
    assert source.read_bytes() == b"source"


@pytest.mark.parametrize("kind", ["duck", "beep"])
def test_synthesize_censor_sounds_writes_valid_mono_wave(tmp_path, kind):
    target = synthesize_censor_sound(kind, tmp_path / f"{kind}.wav")
    with wave.open(str(target), "rb") as audio:
        assert audio.getnchannels() == 1
        assert audio.getsampwidth() == 2
        assert audio.getframerate() == 44100
        assert audio.getnframes() > 1000


@pytest.mark.parametrize("kind", ["duck", "beep", "mute"])
def test_ffmpeg_censor_render_keeps_video_and_audio_and_does_not_modify_source(tmp_path, kind):
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        pytest.skip("FFmpeg/FFprobe are required for the audio-censor integration test")
    source = tmp_path / "source.mp4"
    result = subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "color=c=blue:s=160x120:r=25:d=1",
            "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=1",
            "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(source),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    original_size = source.stat().st_size

    output = render_censored_source(source, tmp_path / f"{kind}.mp4", [(0.25, 0.55)], 1.0, kind)
    streams = json.loads(subprocess.check_output([
        ffprobe, "-v", "error", "-show_streams", "-of", "json", str(output)
    ], text=True))["streams"]
    assert any(stream.get("codec_type") == "video" for stream in streams)
    assert any(stream.get("codec_type") == "audio" for stream in streams)
    assert source.stat().st_size == original_size
    assert not list(tmp_path.glob(".*_duck.wav"))
    assert not list(tmp_path.glob(".*_beep.wav"))
