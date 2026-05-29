# bit3b JSON contract

All agent-facing commands must support `--json` and return a single envelope.

Successful response:

```json
{
  "ok": true,
  "data": {}
}
```

Failed response:

```json
{
  "ok": false,
  "error": {
    "code": "AUTH_REQUIRED",
    "message": "No local authenticated session is available.",
    "hint": "Run bit3b auth status first."
  }
}
```

## Stability rules

- Do not parse human-readable output in AutoBit. Use `--json`.
- Do not emit ANSI color in JSON mode.
- Keep top-level `ok`, `data`, and `error` stable.
- Add optional fields instead of renaming existing fields.
- Homework submission is out of scope for v0.1.
- Authenticated read-only endpoints may require imported headers such as
  `webvpn-cookie`.

## Diagnostics

`bit3b probe all --json` returns endpoint readiness without changing school
state.

```json
{
  "ok": true,
  "data": {
    "submission_enabled": false,
    "endpoints": [
      {
        "name": "lexue_my",
        "requires_session": true,
        "ok": true,
        "status_code": 200,
        "looks_like_login": false
      }
    ]
  }
}
```

## Core entities

### Course

```json
{
  "id": "course-id",
  "name": "Course name",
  "teacher": "Teacher",
  "term": "2025-2026-1",
  "source": "jwms|lexue"
}
```

### Notice

```json
{
  "id": "notice-id",
  "course_id": "course-id",
  "title": "Notice title",
  "published_at": "2026-05-29T12:00:00+08:00",
  "url": "https://...",
  "content": "Optional parsed content"
}
```

### Assignment

```json
{
  "id": "assignment-id",
  "course_id": "course-id",
  "title": "Assignment title",
  "due_at": "2026-06-10T23:59:00+08:00",
  "status": "not_submitted|submitted|closed|unknown",
  "url": "https://...",
  "attachments": []
}
```

### CourseFile

```json
{
  "id": "file-id",
  "course_id": "course-id",
  "name": "slides.pdf",
  "url": "https://...",
  "size": "2.4 MB"
}
```
