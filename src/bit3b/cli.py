from __future__ import annotations

from pathlib import Path
from typing import Annotated, Optional

import typer

from . import __version__
from .config import AppConfig, default_config_path, load_config
from .errors import Bit3bError
from .output import print_result
from .schemas import ResultEnvelope
from .services.auth import AuthService
from .services.jwms import JwmsService
from .services.lexue import LexueService
from .services.papers import PapersService
from .services.probe import ProbeService

app = typer.Typer(
    help="Read-only Beijing Institute of Technology campus CLI for AutoBit.",
    no_args_is_help=True,
)
config_app = typer.Typer(help="Inspect local bit3b configuration.")
auth_app = typer.Typer(help="Manage local authenticated session state.")
credentials_app = typer.Typer(help="Manage saved login metadata and keyring credentials.")
lexue_app = typer.Typer(help="Read Lexue courses, notices, assignments, and files.")
papers_app = typer.Typer(help="Read public BITshare past-paper resources.")
probe_app = typer.Typer(help="Probe read-only endpoint availability.")
snapshot_app = typer.Typer(help="Save read-only endpoint responses for parser development.")

app.add_typer(config_app, name="config")
app.add_typer(auth_app, name="auth")
app.add_typer(credentials_app, name="credentials")
app.add_typer(lexue_app, name="lexue")
app.add_typer(papers_app, name="papers")
app.add_typer(probe_app, name="probe")
app.add_typer(snapshot_app, name="snapshot")


JsonFlag = Annotated[bool, typer.Option("--json", help="Print machine-readable JSON.")]
ConfigPath = Annotated[
    Optional[Path],
    typer.Option("--config", help="Path to config.toml. Defaults to the platform config directory."),
]
TermOption = Annotated[Optional[str], typer.Option("--term", help="Academic term, for example 2025-2026-1.")]
CourseOption = Annotated[str, typer.Option("--course", help="Lexue course id.")]
UrlOption = Annotated[str, typer.Option("--url", help="Authenticated file URL to download.")]
OutOption = Annotated[Path, typer.Option("--out", help="Output directory or file path.")]
ForceFlag = Annotated[bool, typer.Option("--force", help="Overwrite an existing output file.")]
DelayOption = Annotated[float, typer.Option("--delay", help="Seconds to wait between BITshare requests.")]


def _config(path: Optional[Path]) -> AppConfig:
    return load_config(path)


def _run(json_output: bool, action):
    try:
        result = action()
    except Bit3bError as exc:
        result = ResultEnvelope.failure(exc.code, exc.message, exc.hint)
        print_result(result, json_output=json_output)
        raise typer.Exit(1) from exc

    print_result(result, json_output=json_output)


@app.callback()
def main(
    version: Annotated[bool, typer.Option("--version", help="Show bit3b version and exit.")] = False,
):
    if version:
        typer.echo(__version__)
        raise typer.Exit()


@app.command()
def doctor(config: ConfigPath = None, json: JsonFlag = False):
    """Check local configuration and runtime readiness."""

    def action():
        cfg = _config(config)
        data = {
            "version": __version__,
            "config_path": str(cfg.path),
            "data_dir": str(cfg.data_dir),
            "session_file": str(cfg.session_file),
            "submission_enabled": False,
        }
        return ResultEnvelope.success(data=data)

    _run(json, action)


@config_app.command("show")
def config_show(config: ConfigPath = None, json: JsonFlag = False):
    """Show resolved local configuration."""

    def action():
        cfg = _config(config)
        return ResultEnvelope.success(data=cfg.public_dict())

    _run(json, action)


@auth_app.command("status")
def auth_status(config: ConfigPath = None, json: JsonFlag = False):
    """Show whether a local authenticated session is available."""

    def action():
        return AuthService(_config(config)).status()

    _run(json, action)


@auth_app.command("list")
def auth_list(config: ConfigPath = None, json: JsonFlag = False):
    """List imported session keys without printing sensitive values."""

    def action():
        return AuthService(_config(config)).list_keys()

    _run(json, action)


@auth_app.command("logout")
def auth_logout(config: ConfigPath = None, json: JsonFlag = False):
    """Remove local session data."""

    def action():
        return AuthService(_config(config)).logout()

    _run(json, action)


@auth_app.command("import-header")
def auth_import_header(
    name: Annotated[str, typer.Argument(help="Header name, for example webvpn-cookie or Cookie.")],
    value: Annotated[str, typer.Argument(help="Header value.")],
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Import a header needed by read-only school endpoints."""

    def action():
        return AuthService(_config(config)).import_header(name=name, value=value)

    _run(json, action)


@auth_app.command("import-cookie")
def auth_import_cookie(
    name: Annotated[str, typer.Argument(help="Cookie name.")],
    value: Annotated[str, typer.Argument(help="Cookie value.")],
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Import one cookie for read-only school endpoints."""

    def action():
        return AuthService(_config(config)).import_cookie(name=name, value=value)

    _run(json, action)


@auth_app.command("setup-bit101")
def auth_setup_bit101(
    fake_cookie: str = typer.Option(
        ...,
        "--fake-cookie",
        prompt=True,
        hide_input=True,
        help="BIT101 fake-cookie request header value. Stored in the local session file.",
    ),
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Save the BIT101 fake-cookie header for read-only course catalog access."""

    def action():
        return AuthService(_config(config)).setup_bit101(fake_cookie=fake_cookie)

    _run(json, action)


@auth_app.command("login-bit101")
def auth_login_bit101(
    username: str = typer.Option(..., "--username", "-u", help="BIT account/student id."),
    password: str = typer.Option(
        ...,
        "--password",
        "-p",
        prompt=True,
        hide_input=True,
        help="BIT account password. Not stored unless --remember-password is used.",
    ),
    remember_password: bool = typer.Option(
        False,
        "--remember-password",
        help="Store password in the OS keyring for future BIT101 refreshes.",
    ),
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Log in to BIT101 and store only the resulting fake-cookie header."""

    def action():
        return AuthService(_config(config)).login_bit101(
            username=username,
            password=password,
            remember_password=remember_password,
        )

    _run(json, action)


@auth_app.command("login-lexue")
def auth_login_lexue(
    username: str = typer.Option(..., "--username", "-u", help="BIT account/student id."),
    password: str = typer.Option(
        ...,
        "--password",
        "-p",
        prompt=True,
        hide_input=True,
        help="BIT account password. Not stored.",
    ),
    remember_password: bool = typer.Option(
        False,
        "--remember-password",
        help="Store password in the OS keyring for future refreshes.",
    ),
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Log in to Lexue and store only the resulting session Cookie."""

    def action():
        return AuthService(_config(config)).login_lexue(
            username=username,
            password=password,
            remember_password=remember_password,
        )

    _run(json, action)


@auth_app.command("refresh-lexue")
def auth_refresh_lexue(config: ConfigPath = None, json: JsonFlag = False):
    """Refresh Lexue session using a password stored in the OS keyring."""

    def action():
        return AuthService(_config(config)).refresh_lexue()

    _run(json, action)


@auth_app.command("refresh-bit101")
def auth_refresh_bit101(config: ConfigPath = None, json: JsonFlag = False):
    """Refresh BIT101 fake-cookie using a password stored in the OS keyring."""

    def action():
        return AuthService(_config(config)).refresh_bit101()

    _run(json, action)


@auth_app.command("snapshot-lexue-login")
def auth_snapshot_lexue_login(
    out: Path = typer.Option(..., "--out", help="Output HTML path."),
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Save the current Lexue login page HTML for diagnosing SSO changes."""

    def action():
        return AuthService(_config(config)).snapshot_lexue_login(out=out)

    _run(json, action)


@credentials_app.command("status")
def credentials_status(config: ConfigPath = None, json: JsonFlag = False):
    """Show saved credential metadata without printing passwords."""

    def action():
        return AuthService(_config(config)).credentials_status()

    _run(json, action)


@credentials_app.command("setup-lexue")
def credentials_setup_lexue(
    username: str = typer.Option(..., "--username", "-u", help="BIT account/student id."),
    password: str = typer.Option(
        ...,
        "--password",
        "-p",
        prompt=True,
        hide_input=True,
        help="BIT account password. Stored in the OS keyring.",
    ),
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Save Lexue username metadata and keyring password without logging in."""

    def action():
        return AuthService(_config(config)).credentials_setup_lexue(username=username, password=password)

    _run(json, action)


@credentials_app.command("setup-bit101")
def credentials_setup_bit101(
    username: str = typer.Option(..., "--username", "-u", help="BIT account/student id."),
    password: str = typer.Option(
        ...,
        "--password",
        "-p",
        prompt=True,
        hide_input=True,
        help="BIT account password. Stored in the OS keyring for BIT101 refresh.",
    ),
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Save BIT101 username metadata and keyring password without logging in."""

    def action():
        return AuthService(_config(config)).credentials_setup_bit101(username=username, password=password)

    _run(json, action)


@credentials_app.command("clear")
def credentials_clear(config: ConfigPath = None, json: JsonFlag = False):
    """Remove saved credential metadata and keyring passwords."""

    def action():
        return AuthService(_config(config)).credentials_clear()

    _run(json, action)


@app.command()
def schedule(term: TermOption = None, config: ConfigPath = None, json: JsonFlag = False):
    """Read schedule data or schedule calendar subscription metadata."""

    def action():
        return JwmsService(_config(config)).schedule(term=term)

    _run(json, action)


@app.command()
def calendar(config: ConfigPath = None, json: JsonFlag = False):
    """Read BIT schedule calendar subscription metadata."""

    def action():
        return JwmsService(_config(config)).schedule(term=None)

    _run(json, action)


@app.command()
def grades(term: TermOption = None, config: ConfigPath = None, json: JsonFlag = False):
    """Read teaching affairs grade data."""

    def action():
        return JwmsService(_config(config)).grades(term=term)

    _run(json, action)


@app.command("grades-summary")
def grades_summary(term: TermOption = None, config: ConfigPath = None, json: JsonFlag = False):
    """Summarize grade count, numeric average, and total credits."""

    def action():
        return JwmsService(_config(config)).grades_summary(term=term)

    _run(json, action)


@app.command()
def exams(term: TermOption = None, config: ConfigPath = None, json: JsonFlag = False):
    """Read teaching affairs exam data."""

    def action():
        return JwmsService(_config(config)).exams(term=term)

    _run(json, action)


@app.command()
def courses(term: TermOption = None, config: ConfigPath = None, json: JsonFlag = False):
    """Read teaching affairs course list."""

    def action():
        return JwmsService(_config(config)).courses(term=term)

    _run(json, action)


@app.command("sync")
def sync_all(
    out: Path = typer.Option(..., "--out", help="Output directory for a read-only workspace snapshot."),
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Create a read-only local snapshot of Lexue courses for AutoBit."""

    def action():
        return LexueService(_config(config)).sync_all(out=out)

    _run(json, action)


@probe_app.command("all")
def probe_all(config: ConfigPath = None, json: JsonFlag = False):
    """Probe known read-only endpoints."""

    def action():
        return ProbeService(_config(config)).all()

    _run(json, action)


@probe_app.command("bit101")
def probe_bit101(config: ConfigPath = None, json: JsonFlag = False):
    """Probe BIT101-backed read-only endpoints."""

    def action():
        return ResultEnvelope.success(ProbeService(_config(config)).bit101())

    _run(json, action)


@probe_app.command("lexue")
def probe_lexue(config: ConfigPath = None, json: JsonFlag = False):
    """Probe Lexue read-only endpoints."""

    def action():
        return ResultEnvelope.success(ProbeService(_config(config)).lexue())

    _run(json, action)


@snapshot_app.command("get")
def snapshot_get(
    url: str = typer.Option(..., "--url", help="Absolute URL to fetch with the local session."),
    out: Path = typer.Option(..., "--out", help="Output directory or file path."),
    force: ForceFlag = False,
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Save a GET response to a local file for parser development."""

    def action():
        return ProbeService(_config(config)).snapshot(url=url, out=out, force=force)

    _run(json, action)


@lexue_app.command("courses")
def lexue_courses(config: ConfigPath = None, json: JsonFlag = False):
    """List Lexue courses."""

    def action():
        return LexueService(_config(config)).courses()

    _run(json, action)


@lexue_app.command("notices")
def lexue_notices(
    course: str = typer.Option(..., "--course", help="Lexue course id."),
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """List Lexue notices for a course."""

    def action():
        return LexueService(_config(config)).notices(course_id=course)

    _run(json, action)


@lexue_app.command("assignments")
def lexue_assignments(
    course: str = typer.Option(..., "--course", help="Lexue course id."),
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """List Lexue assignments for a course without submitting anything."""

    def action():
        return LexueService(_config(config)).assignments(course_id=course)

    _run(json, action)


@lexue_app.command("files")
def lexue_files(
    course: str = typer.Option(..., "--course", help="Lexue course id."),
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """List Lexue files for a course."""

    def action():
        return LexueService(_config(config)).files(course_id=course)

    _run(json, action)


@lexue_app.command("inspect")
def lexue_inspect(
    course: str = typer.Option(..., "--course", help="Lexue course id."),
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Inspect notices, assignments, and files for one Lexue course."""

    def action():
        return LexueService(_config(config)).inspect(course_id=course)

    _run(json, action)


@lexue_app.command("debug-links")
def lexue_debug_links(
    course: str = typer.Option(..., "--course", help="Lexue course id."),
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """List all supported Moodle module links discovered on one course page."""

    def action():
        return LexueService(_config(config)).debug_links(course_id=course)

    _run(json, action)


@lexue_app.command("search")
def lexue_search(
    course: str = typer.Option(..., "--course", help="Lexue course id."),
    keyword: str = typer.Option(..., "--keyword", help="Keyword to search in the raw course HTML."),
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Search raw course HTML for a keyword and print short contexts."""

    def action():
        return LexueService(_config(config)).search(course_id=course, keyword=keyword)

    _run(json, action)


@lexue_app.command("download")
def lexue_download(
    url: str = typer.Option(..., "--url", help="Authenticated file URL to download."),
    out: Path = typer.Option(..., "--out", help="Output directory or file path."),
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Download a Lexue file without submitting or uploading anything."""

    def action():
        return LexueService(_config(config)).download(url=url, out=out)

    _run(json, action)


@lexue_app.command("resource")
def lexue_resource(
    course: str = typer.Option(..., "--course", help="Lexue course id."),
    url: str = typer.Option(..., "--url", help="Lexue resource or folder URL."),
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Inspect direct download links inside one Lexue resource or folder page."""

    def action():
        return LexueService(_config(config)).resource(course_id=course, url=url)

    _run(json, action)


@lexue_app.command("assignment")
def lexue_assignment(
    course: str = typer.Option(..., "--course", help="Lexue course id."),
    url: str = typer.Option(..., "--url", help="Lexue assignment URL."),
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Inspect one Lexue assignment page without submitting anything."""

    def action():
        return LexueService(_config(config)).assignment(course_id=course, url=url)

    _run(json, action)


@lexue_app.command("download-assignment")
def lexue_download_assignment(
    course: str = typer.Option(..., "--course", help="Lexue course id."),
    url: str = typer.Option(..., "--url", help="Lexue assignment URL."),
    out: Path = typer.Option(..., "--out", help="Output directory."),
    dry_run: bool = typer.Option(False, "--dry-run", help="Plan the work without writing downloads."),
    skip_existing: bool = typer.Option(True, "--skip-existing/--overwrite", help="Skip files that already exist."),
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Download files linked from one Lexue assignment page without submitting anything."""

    def action():
        return LexueService(_config(config)).download_assignment(
            course_id=course,
            url=url,
            out=out,
            dry_run=dry_run,
            skip_existing=skip_existing,
        )

    _run(json, action)


@lexue_app.command("download-folder")
def lexue_download_folder(
    course: str = typer.Option(..., "--course", help="Lexue course id."),
    url: str = typer.Option(..., "--url", help="Lexue folder or resource URL."),
    out: Path = typer.Option(..., "--out", help="Output directory."),
    dry_run: bool = typer.Option(False, "--dry-run", help="Plan the work without writing downloads."),
    skip_existing: bool = typer.Option(True, "--skip-existing/--overwrite", help="Skip files that already exist."),
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Expand one Lexue folder/resource page and download its direct files."""

    def action():
        return LexueService(_config(config)).download_folder(
            course_id=course,
            url=url,
            out=out,
            dry_run=dry_run,
            skip_existing=skip_existing,
        )

    _run(json, action)


@lexue_app.command("download-course")
def lexue_download_course(
    course: str = typer.Option(..., "--course", help="Lexue course id."),
    out: Path = typer.Option(..., "--out", help="Output directory."),
    dry_run: bool = typer.Option(False, "--dry-run", help="Plan the work without writing downloads."),
    skip_existing: bool = typer.Option(True, "--skip-existing/--overwrite", help="Skip files that already exist."),
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Download all direct files discoverable from one Lexue course page."""

    def action():
        return LexueService(_config(config)).download_course(
            course_id=course,
            out=out,
            dry_run=dry_run,
            skip_existing=skip_existing,
        )

    _run(json, action)


@lexue_app.command("sync")
def lexue_sync(
    course: str = typer.Option(..., "--course", help="Lexue course id."),
    out: Path = typer.Option(..., "--out", help="Output directory or file path."),
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Create a local read-only snapshot for one Lexue course."""

    def action():
        return LexueService(_config(config)).sync(course_id=course, out=out)

    _run(json, action)


@papers_app.command("probe")
def papers_probe(
    delay: DelayOption = 1.0,
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Probe the public BITshare resource site."""

    def action():
        return PapersService(_config(config), delay=delay).probe()

    _run(json, action)


@papers_app.command("search")
def papers_search(
    course: str = typer.Option(..., "--course", help="Course keyword, for example 矩阵分析."),
    keyword: str = typer.Option("往年题", "--keyword", help="Resource keyword appended to the course search."),
    page: int = typer.Option(1, "--page", help="Result page to fetch."),
    page_size: int = typer.Option(50, "--page-size", help="Results per page, capped at 100."),
    delay: DelayOption = 1.0,
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Search BITshare public resources for course past papers."""

    def action():
        return PapersService(_config(config), delay=delay).search(
            course=course,
            keyword=keyword,
            page=page,
            page_size=page_size,
        )

    _run(json, action)


@papers_app.command("download")
def papers_download(
    course: str = typer.Option(..., "--course", help="Course keyword, for example 矩阵分析."),
    keyword: str = typer.Option("往年题", "--keyword", help="Resource keyword appended to the course search."),
    out: Path = typer.Option(..., "--out", help="Output directory."),
    page_size: int = typer.Option(50, "--page-size", help="Results per page, capped at 100."),
    dry_run: bool = typer.Option(False, "--dry-run", help="List matching resources without downloading."),
    skip_existing: bool = typer.Option(True, "--skip-existing/--overwrite", help="Skip files that already exist."),
    delay: DelayOption = 1.0,
    config: ConfigPath = None,
    json: JsonFlag = False,
):
    """Download BITshare public resources for one course keyword with request throttling."""

    def action():
        return PapersService(_config(config), delay=delay).download(
            course=course,
            keyword=keyword,
            out=out,
            page_size=page_size,
            dry_run=dry_run,
            skip_existing=skip_existing,
        )

    _run(json, action)
