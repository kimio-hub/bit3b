# Command reference

Run from the project root:

```bash
python bit3b.py COMMAND
```

After installation, `bit3b COMMAND` is also available.

## Runtime

```bash
python bit3b.py doctor --json
python bit3b.py config show --json
```

## Authentication

```bash
python bit3b.py auth login-lexue --username STUDENT_ID --json
python bit3b.py auth login-lexue --username STUDENT_ID --remember-password --json
python bit3b.py auth refresh-lexue --json
python bit3b.py auth login-bit101 --username STUDENT_ID --json
python bit3b.py auth login-bit101 --username STUDENT_ID --remember-password --json
python bit3b.py auth refresh-bit101 --json
python bit3b.py auth status --json
python bit3b.py auth list --json
python bit3b.py auth logout --json
python bit3b.py auth setup-bit101 --fake-cookie "..." --json
python bit3b.py credentials setup-lexue --username STUDENT_ID --json
python bit3b.py credentials setup-bit101 --username STUDENT_ID --json
python bit3b.py credentials status --json
python bit3b.py credentials clear --json
```

Manual fallback:

```bash
python bit3b.py auth import-header Cookie "..."
python bit3b.py auth import-header webvpn-cookie "..."
python bit3b.py auth import-header fake-cookie "..."
```

`auth login-bit101` is the recommended way to obtain and save BIT101
`fake-cookie` automatically. `auth setup-bit101` and
`auth import-header fake-cookie ...` remain available as manual fallbacks.

## Lexue

```bash
python bit3b.py probe lexue --json
python bit3b.py lexue courses --json
python bit3b.py lexue inspect --course COURSE_ID --json
python bit3b.py lexue debug-links --course COURSE_ID --json
python bit3b.py lexue assignment --course COURSE_ID --url ASSIGNMENT_URL --json
python bit3b.py lexue download-assignment --course COURSE_ID --url ASSIGNMENT_URL --out downloads/assignments --dry-run --json
python bit3b.py lexue resource --course COURSE_ID --url RESOURCE_URL --json
python bit3b.py lexue download-folder --course COURSE_ID --url FOLDER_URL --out downloads/lexue --dry-run --json
python bit3b.py lexue download-course --course COURSE_ID --out downloads/lexue --dry-run --json
python bit3b.py lexue sync --course COURSE_ID --out snapshots/lexue --json
python bit3b.py sync --out snapshots/lexue-workspace --json
```

Lexue download commands support `--skip-existing/--overwrite`. Assignment
metadata is best-effort and may include `due_at` and `status` when Lexue exposes
those fields in the page.

## BITshare public resources

```bash
python bit3b.py papers probe --json
python bit3b.py papers search --course "矩阵分析" --json
python bit3b.py papers search --course "矩阵分析" --keyword "期末" --json
python bit3b.py papers download --course "矩阵分析" --out downloads/papers --dry-run --json
python bit3b.py papers download --course "矩阵分析" --out downloads/papers --delay 2 --json
```

`papers` commands are login-free and read-only. They use a default one-second
delay between requests and report `CAMPUS_NETWORK_REQUIRED` / `请在校园网环境下访问网站`
when BITshare is unreachable from the current network.
The default search appends `往年题` to the course name; use `--keyword` to search
another resource label.

## BIT101 / WebVPN

```bash
python bit3b.py probe bit101 --json
python bit3b.py auth login-bit101 --username STUDENT_ID --json
python bit3b.py courses --json
python bit3b.py grades --json
python bit3b.py grades-summary --json
python bit3b.py calendar --json
```

BIT101 course catalog requires `fake-cookie`; `auth login-bit101` obtains it
from BIT101 and stores only the resulting header. `grades` and `calendar`
currently require `webvpn-cookie`.

## Safety

There is no submit command in v0.1.
