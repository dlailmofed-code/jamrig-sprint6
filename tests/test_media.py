from engine.media import MediaInfo, estimate_minutes


def test_estimate_is_positive_and_scales_with_resolution():
    info = MediaInfo("clip.mp4", 600, 1920, 1080, 30, "h264", "aac", "mov,mp4", 100)
    low_1080, high_1080 = estimate_minutes(info, "1080p", 1)
    low_4k, high_4k = estimate_minutes(info, "4k", 1)
    assert 0 < low_1080 < high_1080
    assert low_4k > low_1080
    assert high_4k > high_1080
