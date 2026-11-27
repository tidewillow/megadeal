# Watching beyond the chat

Watches live in SQLite; MCP is stateless over the same registry. A new chat or
MCP process sees the same consented watches. `--mcp` does not start the poller.
Use the existing interval loop separately; there is no new daemon subsystem.

Example systemd unit (adapt paths and private config):

```ini
[Unit]
Description=megadeal public-feed watcher
After=network-online.target
[Service]
Type=simple
WorkingDirectory=/opt/megadeal
ExecStart=/opt/megadeal/.venv/bin/python -m megadeal --config /etc/megadeal/config.yaml --interval 600
User=megadeal
Restart=on-failure
NoNewPrivileges=true
ProtectSystem=strict
ReadWritePaths=/var/lib/megadeal
[Install]
WantedBy=multi-user.target
```

Example Compose command override for a **private local worker**:

```yaml
services:
  watcher:
    build: .
    user: "10001:10001"
    working_dir: /data
    volumes: ["./private-data:/data"]
    command: ["python", "-m", "megadeal", "--config", "/data/config.yaml", "--interval", "600"]
```

Do not expose this write-enabled worker as a public dashboard. The supplied
dashboard Compose file is read-only at the API boundary and binds the host's
loopback address. A zero-UI, hourly release watcher with a Slack webhook is a
deployment alternative. Desktop feeds across forges are a documented surface,
not a shipped desktop application.
