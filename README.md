# bit3b

`bit3b` is a read-only Beijing Institute of Technology campus CLI designed as
the lower-level adapter for AutoBit.

This directory is a standalone project. Run commands from this folder:

```bash
cd bit3b
python bit3b.py doctor --json
```

Full command reference: [docs/commands.md](docs/commands.md).

The first version intentionally excludes homework submission. It focuses on
authenticated read/download workflows that are safe for automation:

- session status and local configuration
- teaching affairs data such as schedule, grades, exams, and courses
- Lexue course, notice, assignment, and file discovery
- BITshare public course resource and past-paper discovery
- structured JSON output for agent callers

## Install for development

```bash
python -m pip install -e ".[dev]"
```

## Commands

```bash
bit3b doctor
bit3b config show --json
bit3b auth status --json
bit3b auth login-lexue --username STUDENT_ID
bit3b auth login-lexue --username STUDENT_ID --remember-password
bit3b auth refresh-lexue
bit3b credentials setup-lexue --username STUDENT_ID
bit3b credentials status --json
bit3b auth import-header fake-cookie "..."
bit3b auth import-header webvpn-cookie "..."
bit3b auth import-cookie SESSION "..."
bit3b schedule --term 2025-2026-1 --json
bit3b calendar --json
bit3b grades --term 2025-2026-1 --json
bit3b grades-summary --json
bit3b exams --term 2025-2026-1 --json
bit3b courses --term 2025-2026-1 --json
bit3b lexue courses --json
bit3b lexue notices --course COURSE_ID --json
bit3b lexue assignments --course COURSE_ID --json
bit3b lexue files --course COURSE_ID --json
bit3b lexue inspect --course COURSE_ID --json
bit3b lexue download-course --course COURSE_ID --out downloads/lexue --dry-run --json
bit3b lexue download-assignment --course COURSE_ID --url ASSIGNMENT_URL --out downloads/assignments --dry-run --json
bit3b sync --out snapshots/lexue-workspace --json
bit3b papers probe --json
bit3b papers search --course "矩阵分析" --json
bit3b papers download --course "矩阵分析" --out downloads/papers --dry-run --json
bit3b probe all --json
bit3b snapshot get --url "https://lexue.bit.edu.cn/my/" --out snapshots/lexue-my.html --json
```

## Safety boundary

`bit3b` v0.1 has no submit command. Any future submission feature must be
implemented as a separate, explicitly confirmed workflow.

## Current adapter path

The initial read-only implementation uses BIT101's documented school endpoints
where possible:

- BIT101 course catalog: requires a valid `fake-cookie`
- schedule and score endpoints: require a valid `webvpn-cookie`
- Lexue course pages: require a valid Lexue/WebVPN session header depending on
  your network path
- BITshare public resources: no login, but may require campus network access

For Lexue, prefer direct login:

```bash
bit3b auth login-lexue --username STUDENT_ID
```

The password is read from a hidden prompt and is not stored. Only the resulting
session cookie is saved locally. If `--remember-password` is provided, the
password is stored in the OS keyring so future `auth refresh-lexue` runs can
renew the session without prompting again.

You can also configure the Lexue username and keyring password without starting
a login request:

```bash
bit3b credentials setup-lexue --username STUDENT_ID
bit3b auth refresh-lexue --json
```

`setup-lexue` writes only username metadata to `credentials.json`; the password
goes to the operating system keyring.

For BIT101/WebVPN-backed endpoints, imported headers are still supported:

```bash
bit3b auth import-header fake-cookie "YOUR_BIT101_FAKE_COOKIE"
bit3b auth import-header webvpn-cookie "YOUR_COOKIE_VALUE"
bit3b auth import-cookie SESSION "YOUR_COOKIE_VALUE"
```

The cookie is stored locally in the bit3b session file and used only as an HTTP
header for read-only requests.

BITshare public resources can be searched without login:

```bash
bit3b papers probe --json
bit3b papers search --course "矩阵分析" --json
bit3b papers search --course "矩阵分析" --keyword "期末" --json
bit3b papers download --course "矩阵分析" --out downloads/papers --dry-run --json
```

These commands use a default one-second delay between requests. If the site is
unreachable from the current network, bit3b returns `CAMPUS_NETWORK_REQUIRED`
with the message `请在校园网环境下访问网站`.
By default, `papers search` and `papers download` append `往年题` to the course
keyword so courseware matches are less noisy.

For AutoBit-style local snapshots, run:

```bash
bit3b sync --out snapshots/lexue-workspace --json
```

This writes `manifest.json`, `courses.json`, and one directory per Lexue course.
Assignment entries include best-effort `due_at` and `status` fields when the
Lexue page exposes them.

## First real-environment check

After importing a valid session header or cookie, run:

```bash
bit3b probe all --json
bit3b courses --json
bit3b schedule --json
bit3b grades --json
bit3b snapshot get --url "https://lexue.bit.edu.cn/my/" --out snapshots/lexue-my.html --json
```

`probe` reports status code, final URL, content type, byte length, redirect
status, and whether the response looks like a login page. `snapshot get` writes
the raw response to disk so parser fixtures can be built from real pages.
