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
python bit3b.py auth status --json
python bit3b.py auth list --json
python bit3b.py auth logout --json
python bit3b.py credentials status --json
python bit3b.py credentials clear --json
```

Manual fallback:

```bash
python bit3b.py auth import-header Cookie "..."
python bit3b.py auth import-header webvpn-cookie "..."
python bit3b.py auth import-header fake-cookie "..."
```

## Lexue

```bash
python bit3b.py probe lexue --json
python bit3b.py lexue courses --json
python bit3b.py lexue inspect --course COURSE_ID --json
python bit3b.py lexue debug-links --course COURSE_ID --json
python bit3b.py lexue assignment --course COURSE_ID --url ASSIGNMENT_URL --json
python bit3b.py lexue download-assignment --course COURSE_ID --url ASSIGNMENT_URL --out downloads/assignments --json
python bit3b.py lexue resource --course COURSE_ID --url RESOURCE_URL --json
python bit3b.py lexue download-folder --course COURSE_ID --url FOLDER_URL --out downloads/lexue --json
python bit3b.py lexue download-course --course COURSE_ID --out downloads/lexue --json
python bit3b.py lexue sync --course COURSE_ID --out snapshots/lexue --json
```

## BIT101 / WebVPN

```bash
python bit3b.py probe bit101 --json
python bit3b.py grades --json
python bit3b.py grades-summary --json
python bit3b.py calendar --json
```

`grades` and `calendar` require `webvpn-cookie`. BIT101 course catalog requires
`fake-cookie`.

## Safety

There is no submit command in v0.1.

