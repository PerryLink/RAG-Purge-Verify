"""ChromaDB 适配器实现"""
from typing import List
from . import BaseEngine, VerificationResult
from ..exceptions import ConnectionError, CollectionNotFoundError


class ChromaEngine(BaseEngine):
    """ChromaDB 引擎实现"""

    def __init__(self):
        self.client = None

    def connect(self, path: str = None, **kwargs) -> None:
        """连接到 ChromaDB"""
        try:
            import chromadb

            if path:
                self.client = chromadb.PersistentClient(path=path)
            else:
                self.client = chromadb.Client()
        except Exception as e:
            raise ConnectionError("ChromaDB", str(e))

    def verify_metadata(
        self,
        collection: str,
        filter_key: str,
        filter_value: str
    ) -> VerificationResult:
        """验证元数据中是否存在残留"""
        try:
            coll = self.client.get_collection(collection)
        except Exception:
            raise CollectionNotFoundError(collection)

        results = coll.get(where={filter_key: filter_value})

        found_count = len(results['ids'])
        residue_items = []

        for i, doc_id in enumerate(results['ids']):
            item = {'id': doc_id}
            if results.get('metadatas') and i < len(results['metadatas']):
                item['metadata'] = results['metadatas'][i]
            residue_items.append(item)

        return VerificationResult(
            found_count=found_count,
            residue_items=residue_items,
            collection_name=collection,
            query_type="metadata"
        )

    def verify_payload(
        self,
        collection: str,
        search_text: str
    ) -> VerificationResult:
        """在 Payload 文本中搜索残留"""
        try:
            coll = self.client.get_collection(collection)
        except Exception:
            raise CollectionNotFoundError(collection)

        # 使用数据库端的文档过滤做真实子串匹配。
        # 不能用 query()：那是向量最近邻查询，集合非空时会把语义相近但
        # 不含目标文本的文档也算作残留，导致合规结论必错。
        results = coll.get(where_document={"$contains": search_text})

        ids = results.get('ids') or []
        found_count = len(ids)
        residue_items = []

        documents = results.get('documents') or []
        for i, doc_id in enumerate(ids):
            item = {'id': doc_id}
            if i < len(documents) and documents[i]:
                item['text'] = documents[i][:100]
            residue_items.append(item)

        return VerificationResult(
            found_count=found_count,
            residue_items=residue_items,
            collection_name=collection,
            query_type="payload"
        )

    def list_collections(self) -> List[str]:
        """列出所有集合"""
        collections = self.client.list_collections()
        return [c.name for c in collections]

    def close(self) -> None:
        """关闭连接"""
        self.client = None
