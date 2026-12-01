from core.progress import ProgressEvent, ProgressStage, ProgressTracker


def test_tracker_aggregates_weighted_stage_progress_and_eta_after_stable_samples():
    now = [0.0]
    events: list[ProgressEvent] = []
    tracker = ProgressTracker(
        events.append,
        weights={ProgressStage.TRANSCRIPTION: 70, ProgressStage.RENDER: 30},
        clock=lambda: now[0],
    )
    tracker.start(ProgressStage.TRANSCRIPTION, "Transcribing")
    now[0] = 1.0
    tracker.update(ProgressStage.TRANSCRIPTION, 5, 10, operation="Transcribing", unit="seconds")
    now[0] = 2.0
    tracker.update(ProgressStage.TRANSCRIPTION, 7, 10, operation="Transcribing", unit="seconds")
    now[0] = 3.0
    event = tracker.update(ProgressStage.TRANSCRIPTION, 8, 10, operation="Transcribing", unit="seconds")

    assert event.stage_percent == 80.0
    assert event.overall_percent == 56.0
    assert event.eta_seconds is not None
    assert [item.overall_percent for item in events] == sorted(item.overall_percent for item in events)


def test_tracker_keeps_unknown_stage_honest_and_completes_at_one_hundred():
    events: list[ProgressEvent] = []
    tracker = ProgressTracker(
        events.append,
        weights={ProgressStage.SCENES: 50, ProgressStage.RENDER: 50},
    )
    started = tracker.start(ProgressStage.SCENES, "Analyzing scenes")
    completed = tracker.complete(ProgressStage.SCENES, "Scene analysis finished")
    tracker.complete(ProgressStage.RENDER, "Rendering finished")

    assert started.stage_percent is None
    assert started.status == "started"
    assert completed.stage_percent == 100.0
    assert events[-1].overall_percent == 100.0
    assert events[-1].status == "completed"
