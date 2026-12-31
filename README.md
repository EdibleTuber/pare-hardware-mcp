# pare-hardware-mcp

An MCP worker that gives PARE a hardware bench: the UART console of a physical
target and, through a relay, its power.

## What it is

The worker runs on the machine the bench is wired to, such as a Raspberry Pi
with a Tigard attached. The console is captured into a memory buffer from the
moment it opens, so output is not lost between reads.

| Tool | Tier | What it does |
|---|---|---|
| `list_devices` | `low` | Lists serial adapters by stable path and serial number. |
| `bench_status` | `low` | Reports adapters, and whether the artifact drive is present and writable. |
| `console_detect_baud` | `low` | Ranks likely baud rates for a line that is producing output. |
| `console_detect_baud_cycling` | `high` | Does the same for a target that only prints at boot, by power-cycling it at each rate. Needs the relay and an open session. |
| `console_open` | `medium` | Opens the console and starts capturing. This can reset the board: opening asserts DTR/RTS. |
| `console_read` | `low` | Reads captured bytes from a cursor, as base64, and reports any that were lost. |
| `console_capture` | `low` | Saves a window of the buffer to a file on the artifact drive. |
| `console_send` | `high` | Sends bytes to the target. |
| `console_status` | `low` | Reports the session's state. |
| `console_close` | `low` | Closes the port and discards the buffer. |
| `power_status` | `high` | Reads the target's power state from the relay. |
| `power_set` | `high` | Turns target power on or off. |
| `power_cycle` | `high` | Turns power off, waits, and turns it back on. |

[`contract.py`](src/pare_hardware_mcp/contract.py) is the authoritative list.
In PARE the tools appear as `hardware_*`, and `high` tools need operator
approval. PARE's `workers.yaml` also sets a `high` floor for this worker, so
PARE asks before every tool, including the ones marked `low` here.

Target voltage is set by a physical switch on the Tigard. The worker can't read
it, so check it before connecting a board.

## Configuration

All configuration is through environment variables, normally set in the systemd
unit. PARE's `workers.yaml` can't pass them to a networked worker.

| Variable | Default | Purpose |
|---|---|---|
| `PARE_HW_DEVICE` | unset | Serial device `console_open` uses when none is given. Use a `/dev/serial/by-id/` path. |
| `PARE_HW_EXPECT_SERIAL` | unset | Serial number the opened adapter must have. |
| `PARE_HW_BUFFER_BYTES` | 64 MiB | Size of the capture buffer. |
| `PARE_HW_SCAN_BUDGET_S` | `12` | Seconds one baud scan may spend sampling. |
| `PARE_HW_REQUEST_DEADLINE_S` | `60` | A scan that would run past this is refused. Keep it in line with `read_timeout` in `workers.yaml`. |
| `PARE_HW_ARTIFACT_ROOT` | unset | Artifact drive's mount point. `console_capture` needs it. |
| `PARE_HW_RELAY_DEVICE` | unset | Relay's serial device. The power tools need it. |
| `PARE_HW_RELAY_CHANNEL` | unset | Relay channel the target's power runs through, 1–4. |
| `PARE_HW_RELAY_POLARITY` | unset | `nc` if the target is powered while the channel is idle, `no` if it is powered while energised. |

The `AGENT_WORKER_*` variables that choose the transport, bind address, port and
request log are described in
[`pare-worker-kit`](https://github.com/EdibleTuber/pare-worker-kit#launching).

## Deployment

PARE reaches this worker over streamable HTTP on the tailnet. There is no
authentication, so the bind address is the access control. The
[systemd unit](systemd/pare-hardware-mcp.service) binds `tailscale0:9102`; its
device paths, serial number and relay wiring describe one particular bench, so
change them for yours.

From a git checkout on the Pi:

```bash
./scripts/bench_deploy.sh --check    # report what differs, change nothing
sudo ./scripts/bench_deploy.sh       # install to /opt/pare/hardware-mcp
```

The script records which commit it deployed. It does not enable or restart the
service, so do that yourself:

```bash
sudo systemctl enable pare-hardware-mcp
sudo systemctl restart pare-hardware-mcp
```

Then run `/worker load hardware` in PARE.

## Development

Needs Python 3.12 or newer. Dependencies are in
[`pyproject.toml`](pyproject.toml).

```bash
pip install -e ".[dev]"
pytest
```

## License

MIT. See [`LICENSE`](LICENSE).
