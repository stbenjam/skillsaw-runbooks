# payments-service

Payment processing service for the storefront. Python 3.12, FastAPI,
PostgreSQL. Deployed to Kubernetes via Argo CD.

## Development

- Run `make test` before pushing changes; the suite must pass.
- Run `make lint` to check formatting; `make format` fixes most issues.
- Database migrations live in `migrations/` and run with `make migrate`.

## Operations

Operational procedures live in `runbooks/`. Each runbook is a standalone
markdown file with YAML frontmatter naming its title and owning team, and
must include the steps to execute and how to roll back.

When an incident requires a procedure that has no runbook, write one as
part of the incident review and add it to `runbooks/catalog.json`.
