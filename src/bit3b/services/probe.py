from __future__ import annotations

from pathlib import Path

from ..config import AppConfig
from ..errors import Bit3bError
from ..http import BitHttpClient
from ..schemas import ResultEnvelope


class ProbeService:
    def __init__(self, config: AppConfig):
        self.config = config

    def all(self) -> ResultEnvelope:
        return ResultEnvelope.success(
            {
                "submission_enabled": False,
                "endpoints": [
                    *self.bit101()["endpoints"],
                    *self.lexue()["endpoints"],
                ],
            }
        )

    def bit101(self) -> dict[str, object]:
        client = BitHttpClient(self.config, base_url=self.config.bit101_base_url)
        endpoints = [
            {"name": "bit101_courses", "requires_session": False, **client.probe("/courses")},
            {"name": "bit101_schedule", "requires_session": True, **client.probe("/courses/schedule")},
            {"name": "bit101_score", "requires_session": True, **client.probe("/score")},
        ]
        return {"source": "bit101", "endpoints": endpoints}

    def lexue(self) -> dict[str, object]:
        client = BitHttpClient(self.config, base_url=self.config.lexue_base_url)
        endpoints = [
            {"name": "lexue_my", "requires_session": True, **client.probe("/my/")},
            {"name": "lexue_calendar_export", "requires_session": True, **client.probe("/calendar/export.php")},
        ]
        return {"source": "lexue", "endpoints": endpoints}

    def snapshot(self, url: str, out: Path, *, force: bool = False) -> ResultEnvelope:
        client = BitHttpClient(self.config)
        try:
            path = client.snapshot(url, out, force=force)
        except FileExistsError as exc:
            raise Bit3bError(
                "SNAPSHOT_EXISTS",
                str(exc),
                "Pass --force to overwrite, or choose a different --out path.",
            ) from exc
        return ResultEnvelope.success({"path": str(path), "submission_enabled": False})
