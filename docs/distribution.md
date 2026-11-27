# Agent and home-server distribution

`skills.json` describes pointers to SKILL.md and llms.txt; it does not duplicate
their contents or imply publication. A catalog publisher could accept entries
with name, description, skill, docs and MCP command. Once a repository is
actually published and reviewed, `npx skills add OWNER/REPOSITORY` is the
distribution shape. OWNER/REPOSITORY is a placeholder, not an existing package.
No publishing or installer has run in this batch.

The Dockerfile/Compose example is one non-root container, host-loopback port,
private data volume, read-only root filesystem, no embedded secrets. No official
image or multi-architecture build has been published. A future app-store listing
for CasaOS/Umbrel/Unraid/Home Assistant/Runtipi/TrueCharts needs an image digest,
architecture list (amd64/arm after testing), data-volume mapping, health probe,
loopback/private access policy and env secret references. These integrations are
documented package shapes, not tested installable store entries.

Never run one-line download-and-execute installers. Tokens/passwords must never
be pasted into an AI conversation. Configure credentials privately on the host.
