from bit3b.parsers.papers import parse_public_search


def test_parse_public_search_maps_files_and_folders():
    payload = {
        "items": [
            {
                "entity_type": "file",
                "id": "file-1",
                "name": "矩阵分析 2023 往年题.pdf",
                "extension": ".pdf",
                "size": 123,
                "download_count": 7,
                "uploaded_at": "2026-03-29T13:28:02Z",
            },
            {
                "entity_type": "folder",
                "id": "folder-1",
                "name": "矩阵分析 往年题",
                "total_size": 456,
            },
        ],
        "total": 2,
    }

    items, total = parse_public_search(payload, course="矩阵分析", base_url="https://app.bitshare.com.cn")

    assert total == 2
    assert items[0].kind == "file"
    assert items[0].year == "2023"
    assert items[0].download_url == "https://app.bitshare.com.cn/api/public/files/file-1/download"
    assert items[1].kind == "folder"
    assert items[1].download_url == "https://app.bitshare.com.cn/api/public/folders/folder-1/download"


def test_parse_public_search_ignores_unusable_items():
    items, total = parse_public_search(
        {"items": [{"entity_type": "file", "name": "missing id"}], "total": 1},
        course="矩阵分析",
        base_url="https://app.bitshare.com.cn",
    )

    assert total == 1
    assert items == []
