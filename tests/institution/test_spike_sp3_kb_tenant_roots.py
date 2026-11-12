"""SP-3 spike: the existing KB engine indexes and retrieves under per-tenant
roots, and the manager cache keeps tenants apart (G §4.3, C4).

Uses a deterministic fake embedding, so no model or network is needed.
"""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("faiss")
pytest.importorskip("llama_index.vector_stores.faiss")

from llama_index.core import Document, Settings  # noqa: E402
from llama_index.core.embeddings import BaseEmbedding  # noqa: E402

from deeptutor.multi_user.knowledge_access import _manager_for  # noqa: E402
from deeptutor.services.rag.pipelines.llamaindex import storage as storage_module  # noqa: E402

_VECTORS = {
    "upi": [1.0, 0.0, 0.0, 0.0],
    "ledger": [0.0, 1.0, 0.0, 0.0],
    "payments": [0.9, 0.1, 0.0, 0.0],
}


class _FakeEmbed(BaseEmbedding):
    def _vec(self, text: str) -> list[float]:
        for key, vector in _VECTORS.items():
            if key in text.lower():
                return vector
        return [0.0, 0.0, 0.0, 1.0]

    def _get_text_embedding(self, text: str) -> list[float]:
        return self._vec(text)

    def _get_query_embedding(self, query: str) -> list[float]:
        return self._vec(query)

    async def _aget_query_embedding(self, query: str) -> list[float]:
        return self._vec(query)

    async def _aget_text_embedding(self, text: str) -> list[float]:
        return self._vec(text)


@pytest.fixture(autouse=True)
def _fake_embed():
    previous = Settings._embed_model
    Settings.embed_model = _FakeEmbed()
    storage_module.clear_index_cache()
    yield
    storage_module.clear_index_cache()
    Settings._embed_model = previous


def _tenant_kb_root(storage_root: Path, tenant_id: str) -> Path:
    return storage_root / tenant_id / "knowledge_bases"


def _index(storage_root: Path, tenant_id: str, kb_key: str, text: str) -> Path:
    kb_root = _tenant_kb_root(storage_root, tenant_id)
    (kb_root / kb_key).mkdir(parents=True, exist_ok=True)
    manager = _manager_for(str(kb_root.resolve()))
    manager.register_knowledge_base(kb_key)
    storage_dir = manager.get_knowledge_base_path(kb_key) / "rag_storage"
    storage_dir.mkdir(parents=True, exist_ok=True)
    assert storage_module.create_index([Document(text=text, id_=f"{tenant_id}-doc")], storage_dir)
    # The engine's own read-path resolution finds the index under the tenant root.
    assert manager.get_rag_storage_path(kb_key) == storage_dir
    return storage_dir


def test_sp3_kb_engine_under_tenant_roots(tmp_path: Path) -> None:
    root = tmp_path / "institution_storage"
    a_dir = _index(root, "tenantA", "handbook", "UPI payments handbook for tenant A")
    b_dir = _index(root, "tenantB", "handbook", "General ledger notes for tenant B")

    # Same kb_key, different tenants: distinct roots and distinct cached managers.
    assert a_dir != b_dir
    assert a_dir.is_relative_to(root / "tenantA")
    assert b_dir.is_relative_to(root / "tenantB")
    mgr_a = _manager_for(str(_tenant_kb_root(root, "tenantA").resolve()))
    mgr_b = _manager_for(str(_tenant_kb_root(root, "tenantB").resolve()))
    assert mgr_a is not mgr_b
    assert mgr_a.list_knowledge_bases() == ["handbook"]

    # Retrieval in tenant A's index never returns tenant B's chunk, and vice versa.
    a_hits = storage_module.retrieve_nodes(a_dir, "ledger", top_k=5)
    b_hits = storage_module.retrieve_nodes(b_dir, "upi", top_k=5)
    assert a_hits and all("tenant A" in hit.node.get_content() for hit in a_hits)
    assert b_hits and all("tenant B" in hit.node.get_content() for hit in b_hits)
