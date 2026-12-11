import sys
from types import ModuleType
from unittest.mock import Mock

import pytest
from ktem.index.file.graph import lightrag_pipelines

from kotaemon.base import Document


@pytest.mark.parametrize(
    ("existing_graph", "operation", "progress", "completion"),
    [
        (False, "Creating", "Indexed", "Indexing"),
        (True, "Updating", "Updated", "Update"),
    ],
)
def test_lightrag_progress_identifies_backend(
    monkeypatch, tmp_path, existing_graph, operation, progress, completion
):
    prompts = ModuleType("lightrag.prompt")
    prompts.__dict__["PROMPTS"] = {}
    monkeypatch.setitem(sys.modules, "lightrag.prompt", prompts)
    monkeypatch.setattr(lightrag_pipelines, "filestorage_path", tmp_path)
    monkeypatch.setattr(
        lightrag_pipelines, "get_default_models_wrapper", lambda: (None,) * 4
    )
    graph = Mock()
    monkeypatch.setattr(lightrag_pipelines, "build_graphrag", lambda *a, **kw: graph)
    _, input_path = lightrag_pipelines.prepare_graph_index_path("graph")
    if existing_graph:
        input_path.mkdir(parents=True)
        (input_path / "graph_chunk_entity_relation.graphml").touch()

    pipeline = lightrag_pipelines.LightRAGIndexingPipeline()
    events = list(pipeline.call_graphrag_index("graph", [Document(text="example")]))

    graph.insert.assert_called_once_with("example")
    assert [event.text for event in events if event.channel == "debug"] == [
        "[LightRAG] Creating/Updating index... This can take a long time.",
        f"[LightRAG] {operation} index: 0 / 1 documents.",
        f"[LightRAG] {progress} 1 / 1 documents.",
        f"[LightRAG] {completion} finished.",
    ]
