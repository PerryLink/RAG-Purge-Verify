"""Chroma 适配器单元测试（使用 fake collection，无需安装 chromadb）"""

from rag_purge_verify.engines.chroma import ChromaEngine


class FakeCollection:
    def __init__(self, ids, documents=None, metadatas=None):
        self.ids = ids
        self.documents = documents or []
        self.metadatas = metadatas or []
        self.calls = []

    def get(self, where=None, where_document=None):
        self.calls.append({"where": where, "where_document": where_document})

        if where is not None:
            indexes = [
                i for i, metadata in enumerate(self.metadatas)
                if all(metadata.get(key) == value for key, value in where.items())
            ]
        elif where_document is not None:
            needle = where_document["$contains"]
            indexes = [
                i for i, document in enumerate(self.documents)
                if document is not None and needle in document
            ]
        else:
            indexes = list(range(len(self.ids)))

        return {
            "ids": [self.ids[i] for i in indexes],
            "documents": [self.documents[i] for i in indexes if self.documents],
            "metadatas": [self.metadatas[i] for i in indexes if self.metadatas],
        }

    def query(self, *args, **kwargs):
        raise AssertionError("verify_payload 不得使用向量最近邻 query()")


class FakeClient:
    def __init__(self, collection):
        self.collection = collection

    def get_collection(self, name):
        return self.collection


def test_verify_payload_uses_document_filter_not_vector_query():
    collection = FakeCollection(
        ids=["a", "b", "c"],
        documents=[
            "alice@example.com was deleted",
            "bob@example.com remains",
            "unrelated document",
        ],
    )
    engine = ChromaEngine()
    engine.client = FakeClient(collection)

    result = engine.verify_payload("chat_history", "alice@example.com")

    assert result.found_count == 1
    assert result.query_type == "payload"
    assert [item["id"] for item in result.residue_items] == ["a"]
    assert collection.calls == [
        {"where": None, "where_document": {"$contains": "alice@example.com"}}
    ]


def test_verify_payload_returns_zero_when_no_document_contains_text():
    collection = FakeCollection(
        ids=["a", "b"],
        documents=["hello world", "another document"],
    )
    engine = ChromaEngine()
    engine.client = FakeClient(collection)

    result = engine.verify_payload("chat_history", "alice@example.com")

    assert result.found_count == 0
    assert result.residue_items == []


def test_verify_metadata_filters_by_metadata():
    collection = FakeCollection(
        ids=["a", "b"],
        metadatas=[
            {"user_id": "user_123"},
            {"user_id": "user_456"},
        ],
    )
    engine = ChromaEngine()
    engine.client = FakeClient(collection)

    result = engine.verify_metadata("user_docs", "user_id", "user_123")

    assert result.found_count == 1
    assert result.residue_items[0]["id"] == "a"
