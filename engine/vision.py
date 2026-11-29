from __future__ import annotations

import base64
import json
import os
from pathlib import Path

from engine.local_models import DEFAULT_OLLAMA_URL, OllamaLocalClient, validate_local_model_name


class VisionAnalyzer:
    def __init__(self, base_url: str | None = None, model: str | None = None, api_key: str | None = None, timeout: int = 120):
        endpoint = (base_url or os.getenv("AUTOCUT_VISION_BASE_URL", DEFAULT_OLLAMA_URL)).rstrip("/")
        if endpoint.endswith("/v1"):
            endpoint = endpoint[:-3]
        self.client = OllamaLocalClient(endpoint, timeout=timeout)
        self.model = validate_local_model_name(model or os.getenv("AUTOCUT_VISION_MODEL", "qwen3-vl:4b"))
        self.timeout = timeout

    def analyze(self, frame_path: str | Path, scene_start: float, scene_end: float) -> dict:
        image = Path(frame_path)
        if not image.exists():
            return self._fallback(scene_start, scene_end, "missing_frame")
        try:
            return self._request(image, scene_start, scene_end)
        except Exception as exc:
            return self._fallback(scene_start, scene_end, f"vision_unavailable:{type(exc).__name__}")

    def _request(self, image: Path, start: float, end: float) -> dict:
        encoded = base64.b64encode(image.read_bytes()).decode("ascii")
        prompt = (
            "Analyze this video frame for an automated editor. Return JSON only with keys: "
            "summary, subjects, setting, action, text_visible, has_face, has_product, visual_hook, "
            "safe_vertical, energy, suggested_style. energy and visual_hook must be 0..1; "
            "safe_vertical must be true or false."
        )
        content = self.client.chat(
            self.model,
            [{"role": "user", "content": prompt, "images": [encoded]}],
            temperature=0.1,
            context_tokens=4096,
            keep_alive=300,
            timeout=self.timeout,
        )
        parsed = self._parse_json(content)
        parsed["source"] = "vision_model"
        parsed["model"] = self.model
        parsed["scene_start"] = start
        parsed["scene_end"] = end
        return parsed

    def close(self) -> bool:
        """Release the vision model before another GPU stage starts."""
        return self.client.unload_model(self.model)

    @staticmethod
    def _parse_json(content: str) -> dict:
        text = content.strip()
        if text.startswith("```"):
            text = text.strip("`")
            if text.startswith("json"):
                text = text[4:]
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("vision model did not return JSON")
        value = json.loads(text[start:end + 1])
        if not isinstance(value, dict):
            raise ValueError("vision model JSON is not an object")
        return value

    @staticmethod
    def _fallback(start: float, end: float, reason: str) -> dict:
        return {
            "summary": "Unanalyzed scene",
            "subjects": [],
            "setting": "unknown",
            "action": "unknown",
            "text_visible": False,
            "has_face": False,
            "has_product": False,
            "visual_hook": 0.25,
            "safe_vertical": True,
            "energy": 0.25,
            "suggested_style": "general",
            "source": "fallback",
            "reason": reason,
            "scene_start": start,
            "scene_end": end,
        }
