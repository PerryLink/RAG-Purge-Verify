"""Qdrant 适配器单元测试（使用 fake scroll，无需安装 qdrant-client）"""

from rag_purge_verify.engines.qdrant import QdrantEngine


class FakePoint:
    def __init__(self, point_id, payload):
        self.id = point_id
        self.payload = payload


class FakeClient:
    def __init__(self, pages):
        self.pages = pages
        self.calls = []

    def scroll(self, collection_name, scroll_filter=None, limit=100, offset=None):
        self.calls.append(
            {
                "collection_name": collection_name,
                "scroll_filter": scroll_filter,
                "limit": limit,
                "offset": offset,
            }
        )
        index = 0 if offset is None else offset
        next_offset = index + 1 if index + 1 < len(self.pages) else None
        return self.pages[index], next_offset


def test_verify_payload_scrolls_all_pages():
    page_one = [FakePoint(f"p{i}", {"text": "nothing here"}) for i in range(100)]
    page_two = [
        FakePoint("p100", {"text": "unrelated"}),
        FakePoint("p101", {"text": "customer@example.com"}),
    ]
    client = FakeClient([page_one, page_two])
    engine = QdrantEngine()
    engine.client = client

    result = engine.verify_payload("support_tickets", "customer@example.com")

    assert result.found_count == 1
    assert [item["id"] for item in result.residue_items] == ["p101"]
    assert [call["offset"] for call in client.calls] == [None, 1]
    assert all(call["limit"] == 100 for call in client.calls)


def test_verify_metadata_scrolls_all_pages():
    client = FakeClient(
        [
            [FakePoint("a", {"user_id": "user_123"})],
            [FakePoint("b", {"user_id": "user_123"})],
        ]
    )
    engine = QdrantEngine()
    engine.client = client
    engine._build_metadata_filter = lambda key, value: ("filter", key, value)

    result = engine.verify_metadata("user_docs", "user_id", "user_123")

    assert result.found_count == 2
    assert [item["id"] for item in result.residue_items] == ["a", "b"]
    assert [call["offset"] for call in client.calls] == [None, 1]
    assert client.calls[0]["scroll_filter"] == ("filter", "user_id", "user_123")
