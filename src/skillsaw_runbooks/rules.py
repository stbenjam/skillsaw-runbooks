"""Lint rules for operational runbooks.

Runbooks reach the lint tree through the ``runbook`` repository type's
``content_paths`` (see :mod:`skillsaw_runbooks.extensions`), so the rules
discover them with ``lint_tree.find()`` like any builtin rule — never by
walking the filesystem.
"""

from typing import Iterator, List

from skillsaw import RepositoryContext, Rule, RuleViolation, Severity
from skillsaw.blocks import ExtraBlock
from skillsaw.utils import frontmatter_key_line, parse_frontmatter

from .extensions import RUNBOOKS_DIR, RunbookCatalogBlock


def runbook_blocks(context: RepositoryContext) -> Iterator[ExtraBlock]:
    """Markdown runbooks in the lint tree (pulled in via content_paths)."""
    runbooks_dir = (context.root_path / RUNBOOKS_DIR).resolve()
    for block in context.lint_tree.find(ExtraBlock):
        if block.path.suffix.lower() != ".md":
            continue
        try:
            block.path.resolve().relative_to(runbooks_dir)
        except ValueError:
            continue
        yield block


class RunbookRequiredSectionsRule(Rule):
    """Every runbook must have the sections an operator needs under pressure."""

    repo_types = {"runbook"}
    config_schema = {
        "sections": {
            "type": "list",
            "default": ["Steps", "Rollback"],
            "description": "Headings every runbook must contain (case-insensitive)",
        },
    }

    @property
    def rule_id(self) -> str:
        return "runbook-required-sections"

    @property
    def description(self) -> str:
        return "Runbooks must contain the required sections (default: Steps, Rollback)"

    def default_severity(self) -> Severity:
        return Severity.WARNING

    def check(self, context: RepositoryContext) -> List[RuleViolation]:
        violations = []
        required = self.config.get("sections", self.config_schema["sections"]["default"])
        for block in runbook_blocks(context):
            headings = {h.text.strip().lower() for h in block.markdown.headings()}
            for section in required:
                if section.strip().lower() not in headings:
                    violations.append(
                        self.violation(
                            f"Runbook is missing a '{section}' section",
                            file_path=block.path,
                        )
                    )
        return violations


class RunbookFrontmatterRule(Rule):
    """Every runbook must say what it is for and who owns it."""

    repo_types = {"runbook"}
    config_schema = {
        "fields": {
            "type": "list",
            "default": ["title", "owner"],
            "description": "Frontmatter fields every runbook must set",
        },
    }

    @property
    def rule_id(self) -> str:
        return "runbook-frontmatter"

    @property
    def description(self) -> str:
        return "Runbooks must have frontmatter with the required fields (default: title, owner)"

    def default_severity(self) -> Severity:
        return Severity.WARNING

    def check(self, context: RepositoryContext) -> List[RuleViolation]:
        violations = []
        required = self.config.get("fields", self.config_schema["fields"]["default"])
        for block in runbook_blocks(context):
            content = block.read_body(strip_code_blocks=False)
            if content is None:
                continue
            frontmatter, _, error_line = parse_frontmatter(content)
            if frontmatter is None:
                message = (
                    "Runbook frontmatter is not valid YAML"
                    if error_line is not None
                    else "Runbook has no YAML frontmatter"
                )
                violations.append(
                    self.violation(message, file_path=block.path, line=error_line)
                )
                continue
            for field in required:
                if field not in frontmatter:
                    violations.append(
                        self.violation(
                            f"Runbook frontmatter is missing '{field}'",
                            file_path=block.path,
                        )
                    )
                elif frontmatter[field] in (None, ""):
                    violations.append(
                        self.violation(
                            f"Runbook frontmatter field '{field}' is empty",
                            file_path=block.path,
                            line=frontmatter_key_line(block.path, field),
                        )
                    )
        return violations


class RunbookCatalogRule(Rule):
    """runbooks/catalog.json, when present, must match the runbooks on disk.

    The catalog is a JSON object with a ``runbooks`` array of paths relative
    to ``runbooks/``. The block is attached to the lint tree by this
    plugin's tree contributor; JSON files carry no line numbers, so
    violations are file-level.
    """

    repo_types = {"runbook"}

    @property
    def rule_id(self) -> str:
        return "runbook-catalog"

    @property
    def description(self) -> str:
        return "runbooks/catalog.json must list every runbook, and only runbooks that exist"

    def default_severity(self) -> Severity:
        return Severity.WARNING

    def check(self, context: RepositoryContext) -> List[RuleViolation]:
        violations = []
        runbooks_dir = (context.root_path / RUNBOOKS_DIR).resolve()
        on_disk = {
            block.path.resolve().relative_to(runbooks_dir).as_posix()
            for block in runbook_blocks(context)
        }
        for block in context.lint_tree.find(RunbookCatalogBlock):
            if block.parse_error:
                violations.append(
                    self.violation(f"Invalid JSON: {block.parse_error}", file_path=block.path)
                )
                continue
            data = block.raw_data
            listed = data.get("runbooks") if isinstance(data, dict) else None
            if not isinstance(listed, list) or not all(isinstance(e, str) for e in listed):
                violations.append(
                    self.violation(
                        "Catalog must be a JSON object with a 'runbooks' array of paths",
                        file_path=block.path,
                    )
                )
                continue
            for entry in listed:
                if entry not in on_disk:
                    violations.append(
                        self.violation(
                            f"Catalog lists '{entry}', which does not exist under runbooks/",
                            file_path=block.path,
                        )
                    )
            for runbook in sorted(on_disk - set(listed)):
                violations.append(
                    self.violation(
                        f"Runbook '{runbook}' is not listed in the catalog",
                        file_path=block.path,
                    )
                )
        return violations
