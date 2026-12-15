"""CLI 退出码测试"""

from typer.testing import CliRunner

import rag_purge_verify.cli as cli


runner = CliRunner()


class FakeEngine:
    def connect(self, **kwargs):
        pass

    def close(self):
        pass


def make_verifier(passed):
    class FakeVerifier:
        def __init__(self, engine, ui):
            pass

        def verify(self, *args, **kwargs):
            return {"passed": passed, "total_found": 0 if passed else 1, "results": []}

    return FakeVerifier


def test_chroma_returns_zero_when_passed(monkeypatch):
    monkeypatch.setattr(cli, "ChromaEngine", FakeEngine)
    monkeypatch.setattr(cli, "Verifier", make_verifier(True))

    result = runner.invoke(
        cli.app,
        ["chroma", "--collection", "docs", "--user-id", "user_123"],
    )

    assert result.exit_code == 0, result.output


def test_chroma_returns_nonzero_when_residue_found(monkeypatch):
    monkeypatch.setattr(cli, "ChromaEngine", FakeEngine)
    monkeypatch.setattr(cli, "Verifier", make_verifier(False))

    result = runner.invoke(
        cli.app,
        ["chroma", "--collection", "docs", "--user-id", "user_123"],
    )

    assert result.exit_code == 1, result.output


def test_qdrant_returns_nonzero_when_residue_found(monkeypatch):
    monkeypatch.setattr(cli, "QdrantEngine", FakeEngine)
    monkeypatch.setattr(cli, "Verifier", make_verifier(False))

    result = runner.invoke(
        cli.app,
        ["qdrant", "--collection", "docs", "--text", "alice@example.com"],
    )

    assert result.exit_code == 1, result.output


def test_missing_check_arguments_returns_nonzero():
    result = runner.invoke(cli.app, ["chroma", "--collection", "docs"])
    assert result.exit_code == 1
