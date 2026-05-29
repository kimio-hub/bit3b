# bit3b roadmap

`bit3b` is the local CLI adapter that AutoBit will call. The first release is
read-only and download-only; it must not submit homework.

## Milestone 1: CLI contract

- `bit3b doctor`
- `bit3b config show`
- `bit3b auth status`
- structured JSON envelope
- stable entity schemas

Done in the initial skeleton.

## Milestone 2: Authentication research

- Identify the current BIT unified authentication flow.
- Decide whether v0.1 supports campus-network direct access, WebVPN, or both.
- Store cookies in `session.json`.
- Implement `bit3b login`, `bit3b auth refresh`, and `bit3b auth logout`.
- Lexue direct login is available through `bit3b auth login-lexue --username ID`.
  It stores only the resulting session cookie, not the password.
- Initial bridge: support `bit3b auth import-header webvpn-cookie VALUE` so
  read-only BIT101 school endpoints can be used before WebVPN login automation
  is implemented.

References to inspect:

- BIT101-GO authentication implementation
- BIT101 Apifox school affairs endpoints
- live BIT JWMS and Lexue redirects

## Milestone 3: JWMS read adapters

Commands:

```bash
bit3b schedule --term 2025-2026-1 --json
bit3b grades --term 2025-2026-1 --json
bit3b exams --term 2025-2026-1 --json
bit3b courses --term 2025-2026-1 --json
```

Acceptance criteria:

- authenticated request succeeds
- response is normalized into schema objects
- parser tests use fixtures
- expired session returns `AUTH_REQUIRED` or `AUTH_EXPIRED`

Current implementation:

- `bit3b courses` calls BIT101's public course catalog.
- `bit3b grades` calls BIT101's `/score` endpoint with imported headers.
- `bit3b schedule` calls BIT101's `/courses/schedule` endpoint with imported
  headers.
- `bit3b exams` remains pending until the endpoint shape is confirmed.

## Milestone 4: Lexue read adapters

Commands:

```bash
bit3b lexue courses --json
bit3b lexue notices --course COURSE_ID --json
bit3b lexue assignments --course COURSE_ID --json
bit3b lexue files --course COURSE_ID --json
```

Acceptance criteria:

- course list maps Lexue ids to names
- notices include title, date, URL, and optional content
- assignments include deadline and submission status
- files include direct download metadata where available

## Milestone 5: Download and sync

Commands:

```bash
bit3b lexue download --url URL --out PATH --json
bit3b lexue sync --course COURSE_ID --out PATH --json
```

Generated layout:

```text
COURSE/
  course.json
  notices.json
  assignments.json
  files.json
  attachments/
```

## Excluded from v0.1

- homework submission
- automatic course selection
- automatic answer generation
- background monitoring
- browser UI
