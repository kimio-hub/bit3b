from __future__ import annotations

from typing import Optional

from ..adapters.bit101 import Bit101Adapter
from ..config import AppConfig
from ..errors import NotImplementedAdapterError
from ..schemas import ResultEnvelope


class JwmsService:
    def __init__(self, config: AppConfig):
        self.config = config
        self.bit101 = Bit101Adapter(config)

    def schedule(self, term: str | None = None) -> ResultEnvelope:
        data = self.bit101.schedule()
        return ResultEnvelope.success({"source": "bit101", "term": term, **data})

    def grades(self, term: str | None = None) -> ResultEnvelope:
        data = self.bit101.grades(detail=term or "")
        return ResultEnvelope.success({"source": "bit101", "term": term, "items": data})

    def grades_summary(self, term: str | None = None) -> ResultEnvelope:
        data = self.bit101.grades(detail=term or "")
        numeric_scores = []
        credits = []
        for item in data:
            score = _to_float(item.get("score"))
            credit = _to_float(item.get("credit"))
            if score is not None:
                numeric_scores.append(score)
            if credit is not None:
                credits.append(credit)
        summary = {
            "course_count": len(data),
            "numeric_score_count": len(numeric_scores),
            "average_score": round(sum(numeric_scores) / len(numeric_scores), 2) if numeric_scores else None,
            "total_credit": round(sum(credits), 2) if credits else None,
        }
        return ResultEnvelope.success({"source": "bit101", "term": term, "summary": summary})

    def exams(self, term: str | None = None) -> ResultEnvelope:
        raise NotImplementedAdapterError("JWMS exams")

    def courses(self, term: str | None = None) -> ResultEnvelope:
        data = self.bit101.courses()
        return ResultEnvelope.success({"source": "bit101", "term": term, "items": data})


def _to_float(value: object) -> Optional[float]:
    if value in (None, ""):
        return None
    try:
        return float(str(value))
    except ValueError:
        return None
