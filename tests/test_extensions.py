"""Tests for the plugin's extension points and CLI."""

import shutil
from pathlib import Path

from skillsaw.context import RepositoryContext

from skillsaw_runbooks.cli import main as cli_main
from skillsaw_runbooks.extensions import (
    RUNBOOK_REPO_TYPE,
    RunbookCatalogBlock,
    contribute_runbook_catalog,
)
from skillsaw_runbooks.rules import runbook_blocks

FIXTURE = Path(__file__).parent / "fixture"


def make_repo(tmp_path):
    repo = tmp_path / "repo"
    shutil.copytree(FIXTURE, repo)
    return repo


def test_repo_type_detection(tmp_path):
    repo = make_repo(tmp_path)
    assert RUNBOOK_REPO_TYPE.detect(repo)

    plain = tmp_path / "plain"
    plain.mkdir()
    assert not RUNBOOK_REPO_TYPE.detect(plain)

    # An empty runbooks/ directory is not enough.
    (plain / "runbooks").mkdir()
    assert not RUNBOOK_REPO_TYPE.detect(plain)


def test_content_paths_pull_runbooks_into_tree(tmp_path):
    repo = make_repo(tmp_path)
    context = RepositoryContext(repo, content_paths=RUNBOOK_REPO_TYPE.content_paths)
    names = sorted(block.path.name for block in runbook_blocks(context))
    assert names == ["cache-flush.md", "db-failover.md", "restart-workers.md"]


def test_contributor_attaches_catalog_block(tmp_path):
    repo = make_repo(tmp_path)
    context = RepositoryContext(repo)
    blocks = contribute_runbook_catalog(context, None)
    assert len(blocks) == 1
    assert isinstance(blocks[0], RunbookCatalogBlock)
    assert blocks[0].path.name == "catalog.json"


def test_contributor_returns_nothing_without_catalog(tmp_path):
    repo = make_repo(tmp_path)
    (repo / "runbooks" / "catalog.json").unlink()
    assert contribute_runbook_catalog(RepositoryContext(repo), None) == []


def test_cli_list(tmp_path, capsys, monkeypatch):
    repo = make_repo(tmp_path)
    monkeypatch.setattr("sys.argv", ["skillsaw-runbooks", "list", str(repo)])
    assert cli_main() == 0
    out = capsys.readouterr().out
    assert "runbooks/db-failover.md: Database failover to the replica — storage-team" in out
    assert "runbooks/cache-flush.md: Flush the Redis cache — (no owner)" in out


def test_cli_list_without_runbooks(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr("sys.argv", ["skillsaw-runbooks", "list", str(tmp_path)])
    assert cli_main() == 1
    assert "No runbooks found" in capsys.readouterr().err


def test_cli_rules(capsys, monkeypatch):
    monkeypatch.setattr("sys.argv", ["skillsaw-runbooks", "rules"])
    assert cli_main() == 0
    out = capsys.readouterr().out
    assert "runbook-required-sections" in out
    assert "runbook-frontmatter" in out
    assert "runbook-catalog" in out
