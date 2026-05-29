from bit3b.parsers.lexue import (
    parse_assignments,
    parse_courses,
    parse_download_links,
    parse_files,
    parse_homework_related_links,
    parse_module_links,
    parse_notices,
    parse_section_links,
)


HTML = """
<html>
  <body>
    <a href="/course/view.php?id=101">高等数学</a>
    <a href="/mod/forum/view.php?id=201">课程公告</a>
    <a href="/mod/forum/discuss.php?d=301">第一次通知</a>
    <a href="/mod/assign/view.php?id=401">作业一</a>
    <a href="/mod/folder/view.php?id=402">作业文件夹</a>
    <a href="/mod/resource/view.php?id=501">第一章课件.pdf</a>
    <a href="/pluginfile.php/abc/slides.pdf">slides.pdf</a>
  </body>
</html>
"""


def test_parse_courses_from_moodle_links():
    courses = parse_courses(HTML, base_url="https://lexue.bit.edu.cn")

    assert len(courses) == 1
    assert courses[0].id == "101"
    assert courses[0].name == "高等数学"
    assert courses[0].source == "lexue"


def test_parse_assignments_from_course_html():
    assignments = parse_assignments(HTML, course_id="101", base_url="https://lexue.bit.edu.cn")

    assert len(assignments) == 1
    assert assignments[0].id == "401"
    assert assignments[0].title == "作业一"


def test_parse_files_from_course_html():
    files = parse_files(HTML, course_id="101", base_url="https://lexue.bit.edu.cn")

    assert len(files) == 3
    assert {item.name for item in files} == {"作业文件夹", "第一章课件.pdf", "slides.pdf"}


def test_parse_notices_from_course_html():
    notices = parse_notices(HTML, course_id="101", base_url="https://lexue.bit.edu.cn")

    assert len(notices) == 2
    assert {item.title for item in notices} == {"课程公告", "第一次通知"}


def test_parse_download_links_from_resource_page():
    html = '<a href="/pluginfile.php/123/mod_resource/content/1/lecture.pdf">lecture.pdf</a>'

    files = parse_download_links(html, course_id="101", base_url="https://lexue.bit.edu.cn")

    assert len(files) == 1
    assert files[0].name == "lecture.pdf"
    assert files[0].url == "https://lexue.bit.edu.cn/pluginfile.php/123/mod_resource/content/1/lecture.pdf"


def test_parse_module_links_includes_assign_and_homework_folder():
    modules = parse_module_links(HTML, course_id="101", base_url="https://lexue.bit.edu.cn")
    homework = parse_homework_related_links(HTML, course_id="101", base_url="https://lexue.bit.edu.cn")

    assert {item.name for item in modules} >= {"作业一", "作业文件夹"}
    assert {item.name for item in homework} == {"作业一", "作业文件夹"}


def test_parse_section_links_finds_course_section_pages():
    html = '<a href="/course/view.php?id=18183&amp;section=1">作业</a>'

    links = parse_section_links(html, base_url="https://lexue.bit.edu.cn")

    assert links == ["https://lexue.bit.edu.cn/course/view.php?id=18183&section=1"]
