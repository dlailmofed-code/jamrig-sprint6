from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import time
from typing import Callable, Literal


class ProgressStage(StrEnum):
    TRANSCRIPTION = "transcription"
    TRANSLATION = "translation"
    SCENES = "scenes"
    RENDER = "render"


ProgressStatus = Literal["started", "progress", "completed", "skipped", "indeterminate"]


@dataclass(frozen=True)
class ProgressEvent:
    stage: ProgressStage
    stage_percent: float | None
    overall_percent: float
    completed: float | int | None
    total: float | int | None
    unit: str | None
    operation: str
    detail: str
    elapsed_seconds: float
    eta_seconds: float | None
    status: ProgressStatus


ProgressCallback = Callable[[ProgressEvent], None]
UnitProgressCallback = Callable[[float | int | None, float | int | None, str], None]


class ProgressTracker:
    """Aggregate honest stage progress into immutable events."""

    def __init__(
        self,
        callback: ProgressCallback | None = None,
        *,
        weights: dict[ProgressStage | str, float] | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.callback = callback
        self.clock = clock
        self.started_at = clock()
        self.weights = {ProgressStage(key): float(value) for key, value in (weights or {}).items()}
        if not self.weights:
            self.weights = {stage: 1.0 for stage in ProgressStage}
        total_weight = sum(max(0.0, value) for value in self.weights.values()) or 1.0
        self.weights = {stage: max(0.0, value) / total_weight for stage, value in self.weights.items()}
        self._stage_percent: dict[ProgressStage, float | None] = {
            stage: None for stage in self.weights
        }
        self._last_overall = 0.0
        self._samples: list[tuple[float, float]] = []

    def _stage(self, stage: ProgressStage | str) -> ProgressStage:
        return stage if isinstance(stage, ProgressStage) else ProgressStage(stage)

    def _overall(self) -> float:
        value = sum(
            self.weights[stage] * ((self._stage_percent.get(stage) or 0.0) / 100.0)
            for stage in self.weights
        )
        return round(min(100.0, max(self._last_overall, value * 100.0)), 3)

    def _eta(self, overall: float) -> float | None:
        now = self.clock()
        self._samples.append((now, overall))
        if len(self._samples) > 8:
            self._samples.pop(0)
        if len(self._samples) < 3:
            return None
        first_time, first_value = self._samples[0]
        elapsed = now - first_time
        delta = overall - first_value
        if elapsed <= 0 or delta <= 0.5 or overall >= 99.9:
            return None
        return max(0.0, (100.0 - overall) * elapsed / delta)

    def emit(
        self,
        stage: ProgressStage | str,
        *,
        stage_percent: float | None = None,
        completed: float | int | None = None,
        total: float | int | None = None,
        unit: str | None = None,
        operation: str = "",
        detail: str = "",
        status: ProgressStatus = "progress",
    ) -> ProgressEvent:
        stage = self._stage(stage)
        if stage not in self.weights:
            raise ValueError(f"stage is not active: {stage.value}")
        if stage_percent is not None:
            stage_percent = min(100.0, max(0.0, float(stage_percent)))
            previous = self._stage_percent.get(stage)
            if previous is not None:
                stage_percent = max(previous, stage_percent)
            self._stage_percent[stage] = stage_percent
        overall = self._overall()
        self._last_overall = overall
        event = ProgressEvent(
            stage=stage,
            stage_percent=stage_percent,
            overall_percent=overall,
            completed=completed,
            total=total,
            unit=unit,
            operation=operation,
            detail=detail,
            elapsed_seconds=max(0.0, self.clock() - self.started_at),
            eta_seconds=self._eta(overall) if status not in {"completed", "skipped"} else None,
            status=status,
        )
        if self.callback is not None:
            self.callback(event)
        return event

    def start(self, stage: ProgressStage | str, operation: str, *, detail: str = "") -> ProgressEvent:
        return self.emit(stage, operation=operation, detail=detail, status="started")

    def update(
        self,
        stage: ProgressStage | str,
        completed: float | int | None,
        total: float | int | None,
        *,
        operation: str,
        detail: str = "",
        unit: str | None = None,
    ) -> ProgressEvent:
        percent = None
        if total is not None and float(total) > 0 and completed is not None:
            percent = min(100.0, max(0.0, float(completed) * 100.0 / float(total)))
        return self.emit(
            stage,
            stage_percent=percent,
            completed=completed,
            total=total,
            unit=unit,
            operation=operation,
            detail=detail,
            status="progress" if percent is not None else "indeterminate",
        )

    def complete(self, stage: ProgressStage | str, operation: str, *, detail: str = "") -> ProgressEvent:
        return self.emit(
            stage, stage_percent=100.0, completed=1, total=1, unit="stage",
            operation=operation, detail=detail, status="completed",
        )

    def skip(self, stage: ProgressStage | str, operation: str, *, detail: str = "") -> ProgressEvent:
        return self.emit(
            stage, stage_percent=100.0, completed=1, total=1, unit="stage",
            operation=operation, detail=detail, status="skipped",
        )

    def unit_callback(self, stage: ProgressStage | str, *, operation: str, unit: str) -> UnitProgressCallback:
        def report(completed: float | int | None, total: float | int | None, detail: str = "") -> None:
            self.update(stage, completed, total, operation=operation, detail=detail, unit=unit)
        return report
