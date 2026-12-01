import shutil
import subprocess

import pytest

from engine.media import probe_media
from engine.promo_render import render_promo


def test_promo_with_jingle_renders_when_source_has_no_audio(tmp_path):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or not shutil.which("ffprobe"):
        pytest.skip("ffmpeg and ffprobe are required for promo render integration test")

    source = tmp_path / "silent.mp4"
    jingle = tmp_path / "jingle.wav"
    output = tmp_path / "promo.mp4"
    subprocess.run(
        [ffmpeg, "-y", "-f", "lavfi", "-i", "color=c=black:s=64x64:r=10", "-t", "1",
         "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(source)],
        check=True, capture_output=True, timeout=60,
    )
    subprocess.run(
        [ffmpeg, "-y", "-f", "lavfi", "-i", "sine=frequency=880:duration=1",
         "-c:a", "pcm_s16le", str(jingle)],
        check=True, capture_output=True, timeout=60,
    )
    assert probe_media(source).audio_codec is None

    render_promo(source, output, 0, 1, width=64, height=64, jingle_path=jingle)

    rendered = probe_media(output)
    assert rendered.video_codec
    assert rendered.audio_codec
