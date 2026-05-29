# Safety policy

`bit3b` v0.1 is read-only and download-only.

## Hard exclusions

- no `submit` command
- no hidden upload endpoint
- no implicit POST that changes school state
- no automatic homework selection for submission

## Allowed side effects

- storing local configuration
- storing local session cookies
- importing user-provided read-only session headers or cookies
- interactive Lexue login that stores only the resulting session cookie
- writing downloaded course files
- writing JSON snapshots
- probing read-only GET endpoints

## Future submission gate

If submission is ever added, it must be a separate milestone with:

- dry-run default
- explicit `--confirm-submit`
- exact assignment id required
- pre-submit summary
- post-submit receipt query
- fixture and manual verification plan
