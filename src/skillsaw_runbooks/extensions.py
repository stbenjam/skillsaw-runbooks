"""Extension points: the ``runbook`` repository type and the catalog block.

- The :class:`PluginRepoType` teaches skillsaw to *recognize* runbook
  repositories. When detected, the plugin's rules activate (they declare
  ``repo_types = {"runbook"}``) and the type's ``content_paths`` pull every
  runbook into content linting, so all builtin ``content-*`` rules cover
  them automatically.
- The tree contributor attaches ``runbooks/catalog.json`` to the lint tree
  as a config block — machine config, never linted as prose — so
  :class:`~skillsaw_runbooks.rules.RunbookCatalogRule` can lint it via
  ``lint_tree.find()``.
"""

from dataclasses import dataclass
from pathlib import Path

from skillsaw.blocks import JsonConfigBlock
from skillsaw.plugins import PluginRepoType

RUNBOOKS_DIR = "runbooks"
CATALOG_NAME = "catalog.json"


def _detect(root: Path) -> bool:
    """A repo is a runbook repo when runbooks/ holds at least one .md file."""
    runbooks = root / RUNBOOKS_DIR
    if not runbooks.is_dir():
        return False
    return next(runbooks.glob("**/*.md"), None) is not None


RUNBOOK_REPO_TYPE = PluginRepoType(
    name="runbook",
    description="Repository with operational runbooks under runbooks/",
    detect=_detect,
    # Pulled into content linting when the type is detected — runbooks are
    # prose an agent (or an engineer at 3am) executes, so they get every
    # builtin content-* rule in addition to this plugin's rules.
    content_paths=["runbooks/**/*.md"],
)


@dataclass(eq=False)
class RunbookCatalogBlock(JsonConfigBlock):
    """runbooks/catalog.json — machine config, never linted as prose."""

    category: str = "runbook-catalog"


def contribute_runbook_catalog(context, root):
    """Attach runbooks/catalog.json to the lint tree when present."""
    catalog_path = context.root_path / RUNBOOKS_DIR / CATALOG_NAME
    if catalog_path.exists():
        return [RunbookCatalogBlock(path=catalog_path)]
    return []
