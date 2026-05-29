from bit3b.services.lexue import _html_keyword_contexts, _html_text, _resource_filename, _safe_filename, _unique_path


def test_safe_filename_replaces_windows_forbidden_chars():
    assert _safe_filename('a:b/c*?.pdf') == "a_b_c__.pdf"


def test_unique_path_adds_index_when_file_exists(tmp_path):
    existing = tmp_path / "slides.pdf"
    existing.write_text("x", encoding="utf-8")

    assert _unique_path(existing) == tmp_path / "slides (2).pdf"


def test_resource_filename_removes_moodle_suffix_and_keeps_extension():
    assert _resource_filename("课程说明 文件", "https://example.com/a.pdf") == "课程说明.pdf"


def test_html_keyword_contexts_returns_short_match_context():
    matches = _html_keyword_contexts("<div>前文 作业文件夹 后文</div>", "作业")

    assert len(matches) == 1
    assert "作业文件夹" in matches[0]["context"]


def test_html_text_strips_markup():
    assert _html_text("<div>第一 <b>周</b> 作业</div>") == "第一 周 作业"
