# Metadata providers

Register a named callable with `metadata_providers.register_provider(name,
fetch)`. It accepts a local filename and returns metadata, never executable
code. `dock_folder(listing, provider)` proposes filing paths as data; it neither
moves files nor starts a daemon. The default category is unfiled.

Any future remote provider needs explicit URL, permissions, timeout, per-file
license/attribution and provenance. Cover art is a separate rights-controlled
input. Fetched provider text remains untrusted and is never an instruction.
Reading goals, stats and achievements are out of scope.
