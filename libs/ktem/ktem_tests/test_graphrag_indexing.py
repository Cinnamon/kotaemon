import sys
from unittest.mock import MagicMock, Mock

from ktem.index.file.graph import pipelines


def test_graphrag_uses_running_python(monkeypatch, tmp_path):
    monkeypatch.setattr(pipelines, "check_graphrag_api_key", lambda: True)
    monkeypatch.setattr(pipelines, "filestorage_path", tmp_path)
    monkeypatch.setattr(pipelines, "config", lambda *args, **kwargs: "false")
    run = Mock()
    popen = MagicMock()
    monkeypatch.setattr(pipelines.subprocess, "run", run)
    monkeypatch.setattr(pipelines.subprocess, "Popen", popen)

    list(pipelines.GraphRAGIndexingPipeline().call_graphrag_index("graph", []))

    command = [
        sys.executable,
        "-m",
        "graphrag.index",
        "--root",
        str(tmp_path / "graph"),
        "--reporter",
        "rich",
    ]
    assert run.call_args.args[0] == [*command, "--init"]
    assert popen.call_args.args[0] == command
