from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Callable


@dataclass(frozen=True)
class DiagnosticItem:
    component: str
    status: str
    message: str
    repair_action: str | None = None


@dataclass(frozen=True)
class DiagnosticReport:
    items: list[DiagnosticItem]

    @property
    def healthy(self) -> bool:
        return all(item.status == "ok" or item.status == "optional_missing" for item in self.items)

    def to_dict(self) -> dict:
        return {"healthy": self.healthy, "items": [asdict(item) for item in self.items]}


@dataclass(frozen=True)
class RepairReport:
    component: str
    status: str
    message: str
    changed_paths: list[str]


class RepairManager:
    """Non-destructive diagnostics with explicitly injected repair actions."""

    def __init__(self, *, actions: dict[str, Callable[[], RepairReport]] | None = None):
        self.actions = actions or {}

    def diagnose(self) -> DiagnosticReport:
        from engine.first_run import has_whisper_weights, whisper_model_path
        from engine.local_models import OllamaLocalClient

        items: list[DiagnosticItem] = []
        whisper_dir = whisper_model_path()
        items.append(DiagnosticItem(
            component="whisper",
            status="ok" if has_whisper_weights(whisper_dir) else "missing",
            message=f"Local Whisper weights {'verified' if has_whisper_weights(whisper_dir) else 'missing or incomplete'}: {whisper_dir}",
            repair_action="repair_whisper",
        ))
        client = OllamaLocalClient(timeout=2.0)
        try:
            available = client.is_available()
        except Exception:
            available = False
        items.append(DiagnosticItem(
            component="ollama",
            status="ok" if available else "missing",
            message="Local Ollama API is reachable" if available else "Local Ollama API did not respond",
            repair_action="repair_runtime",
        ))
        return DiagnosticReport(items)

    def repair(self, component: str) -> RepairReport:
        action = self.actions.get(component)
        if action is None:
            raise ValueError(f"No safe repair action is configured for {component!r}; diagnose first and preserve existing files")
        report = action()
        if report.component != component:
            raise ValueError("Repair action returned a report for a different component")
        return report

    def repair_whisper(self, mode: str = "resume") -> RepairReport:
        if mode not in {"resume", "verify"}:
            raise ValueError("Whisper repair mode must be 'resume' or 'verify'")
        if mode == "verify":
            item = next(item for item in self.diagnose().items if item.component == "whisper")
            return RepairReport("whisper", item.status, item.message, [])
        action = self.actions.get("whisper")
        if action is None:
            raise ValueError("Whisper repair requires an explicitly configured setup action")
        return action()

    def repair_model(self, model_name: str) -> RepairReport:
        action = self.actions.get(f"model:{model_name}")
        if action is None:
            raise ValueError(f"No repair action is configured for model {model_name!r}")
        return action()

    def repair_runtime(self) -> RepairReport:
        action = self.actions.get("runtime")
        if action is None:
            raise ValueError("No runtime repair action is configured; no files or processes were changed")
        return action()

    def verify_all(self) -> DiagnosticReport:
        return self.diagnose()
