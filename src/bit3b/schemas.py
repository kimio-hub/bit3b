from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class ErrorPayload(BaseModel):
    code: str
    message: str
    hint: Optional[str] = None


class ResultEnvelope(BaseModel):
    ok: bool
    data: Any = None
    error: Optional[ErrorPayload] = None

    @classmethod
    def success(cls, data: Any = None) -> "ResultEnvelope":
        return cls(ok=True, data=data)

    @classmethod
    def failure(cls, code: str, message: str, hint: Optional[str] = None) -> "ResultEnvelope":
        return cls(ok=False, error=ErrorPayload(code=code, message=message, hint=hint))


class SessionStatus(BaseModel):
    authenticated: bool
    session_file: str
    account: Optional[str] = None
    expires_at: Optional[str] = None


class Course(BaseModel):
    id: str
    name: str
    teacher: Optional[str] = None
    term: Optional[str] = None
    source: str = "unknown"


class Notice(BaseModel):
    id: str
    course_id: str
    title: str
    published_at: Optional[str] = None
    url: Optional[str] = None
    content: Optional[str] = None


class Assignment(BaseModel):
    id: str
    course_id: str
    title: str
    due_at: Optional[str] = None
    status: Optional[str] = None
    url: Optional[str] = None
    attachments: list[str] = Field(default_factory=list)


class CourseFile(BaseModel):
    id: str
    course_id: str
    name: str
    url: Optional[str] = None
    size: Optional[str] = None


class Grade(BaseModel):
    course_id: Optional[str] = None
    course_name: str
    score: Optional[str] = None
    credit: Optional[str] = None
    term: Optional[str] = None


class Exam(BaseModel):
    course_name: str
    time: Optional[str] = None
    location: Optional[str] = None
    seat: Optional[str] = None
    term: Optional[str] = None


class ScheduleItem(BaseModel):
    course_name: str
    teacher: Optional[str] = None
    location: Optional[str] = None
    weekday: Optional[int] = None
    weeks: Optional[str] = None
    periods: Optional[str] = None
    term: Optional[str] = None
