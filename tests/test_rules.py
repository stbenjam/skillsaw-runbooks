"""Tests for the runbook rules.

Run with: pip install -e '.[dev]' && pytest

Rules discover runbooks through the lint tree, so the tests register the
plugin's extension points on the RepositoryContext the same way skillsaw
does in a real run: the repo type's content_paths pull runbooks/**/*.md
into the tree, and the contributor attaches catalog.json.
"""

import shutil
from pathlib import Path

from skillsaw.context import RepositoryContext

from skillsaw_runbooks import SKILLSAW_RULES
from skillsaw_runbooks.extensions import RUNBOOK_REPO_TYPE, contribute_runbook_catalog
from skillsaw_runbooks.rules import (
    RunbookCatalogRule,
    RunbookFrontmatterRule,
    RunbookRequiredSectionsRule,
)

FIXTURE = Path(__file__).parent / "fixture"


def make_repo(tmp_path):
    repo = tmp_path / "repo"
    shutil.copytree(FIXTURE, repo)
    return repo


def make_context(repo):
    context = RepositoryContext(repo, content_paths=RUNBOOK_REPO_TYPE.content_paths)
    context.plugin_tree_contributors.append(("runbooks", contribute_runbook_catalog))
    return context


def test_rules_are_exported():
    assert RunbookRequiredSectionsRule in SKILLSAW_RULES
    assert RunbookFrontmatterRule in SKILLSAW_RULES
    assert RunbookCatalogRule in SKILLSAW_RULES


# ---------------------------------------------------------------------------
# runbook-required-sections
# ---------------------------------------------------------------------------


def test_missing_section_is_flagged(tmp_path):
    context = make_context(make_repo(tmp_path))
    violations = RunbookRequiredSectionsRule().check(context)
    assert len(violations) == 1
    assert violations[0].file_path.name == "cache-flush.md"
    assert "'Rollback'" in violations[0].message


def test_sections_are_matched_case_insensitively(tmp_path):
    repo = make_repo(tmp_path)
    runbook = repo / "runbooks" / "cache-flush.md"
    runbook.write_text(
        runbook.read_text(encoding="utf-8") + "\n## ROLLBACK\n\nRe-deploy the previous tag.\n",
        encoding="utf-8",
    )
    assert RunbookRequiredSectionsRule().check(make_context(repo)) == []


def test_configured_sections_override_default(tmp_path):
    context = make_context(make_repo(tmp_path))
    rule = RunbookRequiredSectionsRule({"sections": ["Verification"]})
    violations = rule.check(context)
    # No fixture runbook has a Verification section.
    assert len(violations) == 3
    assert all("'Verification'" in v.message for v in violations)


def test_heading_inside_code_fence_does_not_count(tmp_path):
    repo = make_repo(tmp_path)
    runbook = repo / "runbooks" / "cache-flush.md"
    runbook.write_text(
        runbook.read_text(encoding="utf-8") + "\n```\n## Rollback\n```\n",
        encoding="utf-8",
    )
    violations = RunbookRequiredSectionsRule().check(make_context(repo))
    assert len(violations) == 1
    assert violations[0].file_path.name == "cache-flush.md"


# ---------------------------------------------------------------------------
# runbook-frontmatter
# ---------------------------------------------------------------------------


def test_missing_field_is_flagged(tmp_path):
    context = make_context(make_repo(tmp_path))
    violations = RunbookFrontmatterRule().check(context)
    assert len(violations) == 1
    assert violations[0].file_path.name == "cache-flush.md"
    assert "'owner'" in violations[0].message


def test_missing_frontmatter_is_flagged(tmp_path):
    repo = make_repo(tmp_path)
    (repo / "runbooks" / "cache-flush.md").write_text(
        "# Cache flush\n\n## Steps\n\n1. Flush.\n\n## Rollback\n\nNone.\n",
        encoding="utf-8",
    )
    violations = RunbookFrontmatterRule().check(make_context(repo))
    assert len(violations) == 1
    assert "no YAML frontmatter" in violations[0].message


def test_empty_field_reports_its_line(tmp_path):
    repo = make_repo(tmp_path)
    (repo / "runbooks" / "cache-flush.md").write_text(
        "---\ntitle: Flush the Redis cache\nowner:\n---\n\n"
        "# Cache flush\n\n## Steps\n\n1. Flush.\n\n## Rollback\n\nNone.\n",
        encoding="utf-8",
    )
    violations = RunbookFrontmatterRule().check(make_context(repo))
    assert len(violations) == 1
    assert "'owner' is empty" in violations[0].message
    assert violations[0].line == 3


def test_configured_fields_override_default(tmp_path):
    context = make_context(make_repo(tmp_path))
    rule = RunbookFrontmatterRule({"fields": ["title"]})
    # Every fixture runbook has a title, so nothing fires.
    assert rule.check(context) == []


# ---------------------------------------------------------------------------
# runbook-catalog
# ---------------------------------------------------------------------------


def test_catalog_mismatches_are_flagged(tmp_path):
    context = make_context(make_repo(tmp_path))
    violations = RunbookCatalogRule().check(context)
    messages = sorted(v.message for v in violations)
    assert len(violations) == 2
    assert "'decommission-shard.md', which does not exist" in messages[0]
    assert "'restart-workers.md' is not listed" in messages[1]
    assert all(v.file_path.name == "catalog.json" for v in violations)


def test_catalog_in_sync_passes(tmp_path):
    repo = make_repo(tmp_path)
    (repo / "runbooks" / "catalog.json").write_text(
        '{"runbooks": ["cache-flush.md", "db-failover.md", "restart-workers.md"]}\n',
        encoding="utf-8",
    )
    assert RunbookCatalogRule().check(make_context(repo)) == []


def test_absent_catalog_is_not_required(tmp_path):
    repo = make_repo(tmp_path)
    (repo / "runbooks" / "catalog.json").unlink()
    assert RunbookCatalogRule().check(make_context(repo)) == []


def test_invalid_catalog_json_is_flagged(tmp_path):
    repo = make_repo(tmp_path)
    (repo / "runbooks" / "catalog.json").write_text("{not json", encoding="utf-8")
    violations = RunbookCatalogRule().check(make_context(repo))
    assert len(violations) == 1
    assert "Invalid JSON" in violations[0].message


def test_catalog_without_runbooks_array_is_flagged(tmp_path):
    repo = make_repo(tmp_path)
    (repo / "runbooks" / "catalog.json").write_text('{"runbooks": "nope"}\n', encoding="utf-8")
    violations = RunbookCatalogRule().check(make_context(repo))
    assert len(violations) == 1
    assert "'runbooks' array" in violations[0].message
