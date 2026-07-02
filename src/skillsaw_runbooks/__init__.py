"""skillsaw-runbooks: lint operational runbooks as agent content.

The ``skillsaw.plugins`` entry point in pyproject.toml points here; the
``SKILLSAW_*`` declarations below are what skillsaw discovers:

- ``SKILLSAW_RULES`` — the rule classes the plugin provides
- ``SKILLSAW_REPO_TYPES`` — the ``runbook`` repository type, detected when
  a repo has markdown files under ``runbooks/``; its ``content_paths``
  pull those files into skillsaw's content linting
- ``SKILLSAW_TREE_CONTRIBUTORS`` — attaches ``runbooks/catalog.json`` to
  the lint tree as a config block so the catalog rule can lint it
"""

from .extensions import RUNBOOK_REPO_TYPE, contribute_runbook_catalog
from .rules import RunbookCatalogRule, RunbookFrontmatterRule, RunbookRequiredSectionsRule

SKILLSAW_RULES = [
    RunbookRequiredSectionsRule,
    RunbookFrontmatterRule,
    RunbookCatalogRule,
]

SKILLSAW_REPO_TYPES = [RUNBOOK_REPO_TYPE]

SKILLSAW_TREE_CONTRIBUTORS = [contribute_runbook_catalog]
