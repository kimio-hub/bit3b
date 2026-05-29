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
- searching and downloading public BITshare resources with request throttling

## Network boundaries

BITshare public resource commands are login-free but may require the BIT campus
network. When the site cannot be reached, bit3b returns `CAMPUS_NETWORK_REQUIRED`
with `请在校园网环境下访问网站` instead of retrying aggressively or attempting to
bypass access controls.

## Future submission gate

If submission is ever added, it must be a separate milestone with:

- dry-run default
- explicit `--confirm-submit`
- exact assignment id required
- pre-submit summary
- post-submit receipt query
- fixture and manual verification plan
