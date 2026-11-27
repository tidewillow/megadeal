# Contributing catalog data

No account in megadeal is required. Non-technical route: edit one Markdown
file under megadeal/data/education, preview the text, and open a PR using your
code host. Front-matter uses one `key: JSON-value` per line (a small stdlib
parser, not arbitrary YAML or executable MDX). Include provider, kind
(training/formal-cert), career_path, prerequisites, study_recommendations,
path_position, course/university where relevant, and links with kind/url/language.
Record evidence_url/evidence_kind; a course link does not prove a free certificate.
List licenses never grant rights over linked course material. Stale old-semester
links remain stale until someone checks them; never advance dates automatically.

For practice, write your own question and explanation, choose a GitHub category
(Foundations, Actions, Advanced Security, Administration, Copilot), and submit
the question via PR. Never copy real examination questions or third-party banks.

Data quality gate: one entry per PR, alphabetized within its source category,
short factual descriptions, no marketing-tool submissions, an actual free tier
required. Include what you get, how to get it, requirements, the catch, cost_kind,
free_status/evidence, capability fields, official provenance/date and rights.
Unverified submissions stay pending. Suggest a missing self-hosted app via an
issue with three fields: name, URL, what it replaces. A reviewer reads license
and deployment bindings from the repository before app audit approval.

Use CLEANING.md, run `.venv/bin/python -m pytest tests -q`, and run
`scripts/verify_catalog_sources.py`. Never include keys, personal data, binaries,
vendor giveaway key sets or bulk copyrighted link collections in a contribution.

Batch C's PR submission template, local branch-file interchange, issue intake,
moderation/trust thresholds and community-library validation requirements are
documented in `contributing-batch-c.md`. These additions never auto-publish.
