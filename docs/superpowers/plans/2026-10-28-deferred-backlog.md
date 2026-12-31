# Deferred-Backlog Fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: subagent-driven-development — executed in
> this workspace's local variant: one `editor` subagent per task (fully-specified brief,
> makes the change, runs the tests, never commits), the controller runs the suites and
> commits on `main` with explicit paths, one whole-branch `reviewer` at the end, and a
> `mutator` pass on the new pins (survivors go to the reviewer). Steps use checkbox
> syntax. The execution method was approved with the design (2026-10-27).

**Goal:** Close the deferred "specified fixes" backlog from the console-capture plan's
review — add the missing safety-net tests, pin one contract drift, fix the flaky
live-service test, clean up stale comments and imports — with **no user-visible
behavior change**.

**Architecture:** Five small tasks across three repos: pare-hardware-mcp (T1 hygiene,
T2 contract drift, T3 behavior pins), PARE (T4 flaky test + yaml comment), agent_core
(T5 coverage pins). T3 and T5 are test-only: if a T3 test fails against the current
handler, that is a real finding — STOP and report it; do not fix the handler.

**Tech Stack:** Python 3.12 (hw, PARE) / 3.13 (agent_core), pytest, FastMCP (hw),
urllib (PARE live probe). All test rigs already exist.

**Spec:** the backlog at `.superpowers/handoff-2026-10-16.md:67–95` (item → task map in
Global Constraints); the behavior pins argue from
`docs/superpowers/specs/2026-10-01-console-capture-artifact-design.md`
(§5.1 no-such-session, §5.6 mid-handler close, §5.7 kit messages verbatim).

## Global Constraints

- **No behavior change.** T2 fixes the contract *document* to match the wire the
  handler already ships (FastMCP derives the wire schema from the handler signature:
  `to_cursor: int | None = None`). No handler code moves in any task.
- **TDD:** RED before GREEN for every new pin of currently-unpinned behavior (T2, T3).
  T5 pins already-correct shipped behavior — no RED exists; the mutation pass proves
  the pins catch breakage (ruling, ledger).
- **Test runner:** `.venv/bin/python -m pytest` in each repo. Never `uv run`.
- **Commits:** controller only, on `main`, explicit paths, never `git add -A`. The
  `editor` subagent never commits. HARD STOP: no push, no merge (operator-only).
- **Baselines (2026-10-27):** hw 356 passed; PARE 2 failed (pre-existing
  `risk_overrides` — not a regression) / 646 passed / 7 skipped; agent_core 1128 passed.
- **The ledger is gitignored; never commit it.**
- **House test style:** pin handler/kit messages verbatim (`out["error"] == msg`);
  reconstruct kit-internal values (regex patterns) from the installed kit rather than
  retyping them.
- **Item → task map:** T1 = wire-contract import trim, test_tools_capture unused
  import, kit import ordering (tools.py:59), EROFS fixture bare name, anachronistic
  skipif reason, INSTALL.md `:186`→`:183` (plus discovered `:194`→`:191`). T2 =
  `to_cursor` nullability + no-`required` pin. T3 = M12 invalid name, M08 pre-check,
  §5.6 mid-handler close, §5.1 no-such-session, M14 evicted∧empty, wrap-race
  strengthen, _FillingBuffer timing. T4 = arcticbase 409 + workers.yaml re-read
  comment. T5 = summary guard / falsy err + 500-char bound.

## Review Focus

1. The eviction pre-check (tools.py) is removed in a future edit and only the
   post-read `dropped` path remains → the M08 pin (T3) must be the test that fails.
2. The contract's `to_cursor` re-tightens to `"integer"`, or a `"required"` list
   reappears → the T2 pin fails.
3. The `"summary" not in payload` guard or the `and err` truthiness drops from
   agent_core's error probe → a healthy frida run audits as `error` → the T5 pin fails.
4. The 500-char audit-detail bound changes → the T5 pin fails.
5. The kit's EROFS message shape (bare temp name) drifts from the handler's verbatim
   pin → the T1 fixture, now matching installed kit v0.3.0, keeps the two honest.

---

### Task 1: pare-hardware-mcp hygiene (imports, stale comments, stale cites, EROFS fixture)

**Repo root:** `/mnt/secondary/projects/pare-hardware-mcp`

**Files:**
- Modify: `src/pare_hardware_mcp/tools.py` (import block at lines 59–60)
- Modify: `tests/integration/test_wire_contract.py:5-7`
- Modify: `tests/unit/test_tools_capture.py` (lines 21–23, 57, 259–260, 282–284)
- Modify: `systemd/pare-hardware-mcp.service:47`

**Interfaces:**
- Consumes: nothing.
- Produces: nothing. (Hygiene; later tasks see a file with trimmed imports — T3 adds
  its own imports independently.)

- [ ] **Step 1: Kit import ordering in `src/pare_hardware_mcp/tools.py`**

Current (lines 59–60, the kit import is wedged between two local imports):

```python
from pare_worker_kit import ArtifactPathError, ArtifactWriteError, open_artifact
from pare_hardware_mcp.session import SessionError, SessionManager
```

Target — local module imports alphabetical (config, devices, relay, ringbuffer,
session), third-party kit import last:

```python
from pare_hardware_mcp.session import SessionError, SessionManager
from pare_worker_kit import ArtifactPathError, ArtifactWriteError, open_artifact
```

- [ ] **Step 2: Trim `tests/integration/test_wire_contract.py:5-7` to the three names
  the file body uses** (lines 19–21 use `RISK_TIER_META_KEY`, `PRODUCES_META_KEY`,
  `VALID_RISK_TIERS`; the other three imports are unused):

```python
from pare_worker_kit import (PRODUCES_META_KEY, RISK_TIER_META_KEY,
                              VALID_RISK_TIERS)
```

- [ ] **Step 3: Drop the unused `PRODUCES_ARTIFACT` from
  `tests/unit/test_tools_capture.py:21-23`** (used nowhere in that file):

```python
from pare_worker_kit import (RESERVED_SLUG_ARG, RESERVED_DRIVE_ID_ARG,
                              ArtifactWriteError, DriveReadOnlyError)
```

- [ ] **Step 4: Fix the sentinel-recipe cite in the `rig` fixture comment
  (`tests/unit/test_tools_capture.py:57`).** The uuidgen recipe
  (`uuidgen > /mnt/bench-store/.bench-store-id`) is at
  `/mnt/secondary/projects/PARE/bench/INSTALL.md:191`; the file shifted since the
  `:194` cite. Change `# bench/INSTALL.md:194 recipe` → `# bench/INSTALL.md:191 recipe`.

- [ ] **Step 5: Fix the anachronistic skipif reason
  (`tests/unit/test_tools_capture.py:259-260`).** The test is the EACCES case; the
  reason talks about EROFS. Change

```python
@pytest.mark.skipif(os.geteuid() == 0,
                    reason="root bypasses mode bits; EROFS is untestable")
```

to

```python
@pytest.mark.skipif(os.geteuid() == 0,
                    reason="root bypasses file mode bits; chmod 555 cannot yield "
                           "EACCES as root")
```

- [ ] **Step 6: Make the EROFS fixture match the kit's actual message shape
  (`tests/unit/test_tools_capture.py:278-284`).** The test is a seam stand-in: it
  injects the kit's own exception carrying the kit's own message, so the message must
  have the shape the installed kit actually emits. Kit v0.3.0
  (`pare_worker_kit/artifacts.py:929`) sets `temp_name = name + "+partial"` — a BARE
  name, not a path — and the EROFS message interpolates `{temp_name!r}`. Change

```python
    temp = str(root / SLUG / "a+partial")
```

to

```python
    temp = "a+partial"   # bare name: kit v0.3.0 interpolates name + "+partial"
                          # (artifacts.py:929), not a path — the seam stand-in must
                          # match the shape the kit really emits
```

  (leave the `msg` construction and the `out["error"] == msg` assertion untouched).

- [ ] **Step 7: Fix the stale fstab cite in `systemd/pare-hardware-mcp.service:47`.**
  The nofail fstab line is at `bench/INSTALL.md:183`. Change
  `# (PARE bench/INSTALL.md:186); a Pi that boots without it has an empty` →
  `# (PARE bench/INSTALL.md:183); a Pi that boots without it has an empty`.

- [ ] **Step 8: Run the suite**

Run: `cd /mnt/secondary/projects/pare-hardware-mcp && .venv/bin/python -m pytest tests/ -q`
Expected: **356 passed** (unchanged count — no new tests; the EROFS test still passes
because it pins the injected message verbatim, and the injection now matches the kit).

- [ ] **Step 9: Controller commits (editor does not commit)**

```bash
git add src/pare_hardware_mcp/tools.py tests/integration/test_wire_contract.py tests/unit/test_tools_capture.py systemd/pare-hardware-mcp.service
git commit -m "chore: capture hygiene — import order and trims, stale cites, skipif reason, EROFS fixture bare name"
```

---

### Task 2: pare-hardware-mcp contract drift (to_cursor nullability) + no-required pin

**Repo root:** `/mnt/secondary/projects/pare-hardware-mcp`

**Files:**
- Modify: `src/pare_hardware_mcp/contract.py` (the `to_cursor=` line of the
  `console_capture` ToolSpec, ~line 123)
- Test: `tests/unit/test_contract.py` (append one test)

**Interfaces:**
- Consumes: `TOOL_SPECS` from `pare_hardware_mcp.contract` (already imported by the
  test file).
- Produces: nothing.

Ruling (ledger): **no cross-schema diff test** between the contract `input_schema`
and the FastMCP-derived wire schema — that would couple a unit test to FastMCP's
serialization; the two targeted pins cover the drifted fields.

- [ ] **Step 1: Write the failing pin** — append to `tests/unit/test_contract.py`:

```python
def test_console_capture_input_schema_has_no_required_list_and_null_to_cursor():
    # F6: the wire schema is FastMCP-derived from the handler signature
    # (tools.py console_capture: `to_cursor: int | None = None`), so the contract
    # document must say integer-OR-null — an explicit null is legal on the wire.
    # The "no required list" constraint from the plan text is pinned here, not
    # only in prose.
    spec = next(s for s in TOOL_SPECS if s.name == "console_capture")
    assert "required" not in spec.input_schema
    assert spec.input_schema["properties"]["to_cursor"]["type"] == ["integer", "null"]
```

- [ ] **Step 2: Run it to verify it fails**

Run: `cd /mnt/secondary/projects/pare-hardware-mcp && .venv/bin/python -m pytest tests/unit/test_contract.py -q`
Expected: FAIL — `to_cursor` is `{"type": "integer"}`, not `["integer", "null"]`.

- [ ] **Step 3: Fix the contract** — in `src/pare_hardware_mcp/contract.py`, the
  `console_capture` entry's `_in(...)` call:

```python
                 to_cursor={"type": "integer"},
```
→
```python
                 to_cursor={"type": ["integer", "null"]},
```

- [ ] **Step 4: Run the test, then the suite**

Run: `.venv/bin/python -m pytest tests/ -q`
Expected: **357 passed** (356 + the new pin).

- [ ] **Step 5: Controller commits**

```bash
git add src/pare_hardware_mcp/contract.py tests/unit/test_contract.py
git commit -m "contract: to_cursor is integer|null on the wire; pin the no-required-list constraint"
```

---

### Task 3: pare-hardware-mcp behavior pins (seven tests)

**Repo root:** `/mnt/secondary/projects/pare-hardware-mcp`

**Files:**
- Test: `tests/unit/test_tools_capture.py` (add one import; append six tests;
  strengthen one assertion in the existing wrap-race test at line 237)

**Interfaces:**
- Consumes: the existing `rig` fixture, `FakeSession`, `FakeManager`, `reserved()`,
  `SENTINEL`, `SLUG` (all in the test file); `CaptureBuffer` (already imported);
  `tools.console_capture(session, name, from_cursor=0, to_cursor=None, **reserved())`.
- Produces: nothing.

**If any new test fails against the current handler, STOP and report** — these pin
shipped behavior; a failure is a real finding, not a test bug.

- [ ] **Step 1: Add the `SessionError` import** — after the `ringbuffer` import line
  (`from pare_hardware_mcp.ringbuffer import CaptureBuffer`), keeping local imports
  alphabetical:

```python
from pare_hardware_mcp.session import SessionError
```

- [ ] **Step 2: Append the §5.1 no-such-session pin**

```python
async def test_no_such_session_is_refused_before_any_precheck(rig):
    # §5.1: the manager lookup is the first gate — named error, nothing opened.
    mgr, root = rig
    out = json.loads(await tools.console_capture(
        session="nope", name="a", **reserved()))
    assert out["error"] == "no such session 'nope'"
    assert not (root / SLUG).exists()
```

- [ ] **Step 3: Append the M08 eviction-pre-check pin.** The pre-check and the
  post-read `dropped` path emit byte-identical messages single-threaded, so the only
  pin that isolates the pre-check is a buffer whose `read()` raises: the pre-check
  path never reaches it, and deleting the pre-check turns this into the injected
  error.

```python
async def test_the_eviction_precheck_fires_without_reading_the_buffer(rig):
    class _ReadRaises(CaptureBuffer):
        def __init__(self):
            super().__init__(capacity=64)
            self.append(b"x" * 80)      # head=80, oldest=16: from=0 is evicted
        def read(self, cursor, limit=None):
            raise SessionError(
                "M08: read reached despite the eviction pre-check")
    mgr, root = rig
    mgr.current.buffer = _ReadRaises()
    out = json.loads(await tools.console_capture(
        session="s-1", name="a", from_cursor=0, **reserved()))
    assert "oldest retained byte 16" in out["error"]
    assert "M08" not in out["error"]
    assert not (root / SLUG).exists()
```

- [ ] **Step 4: Append the §5.6 mid-handler-close pin.** Mirrors the real mechanism:
  `Session.buffer` raises `SessionError` once close discards the capture
  (session.py:180-188).

```python
class _ClosedSession:
    id = "s-1"

    @property
    def buffer(self):
        raise SessionError(
            "session s-1 is closed and its capture was discarded")


async def test_a_close_landing_mid_handler_is_a_named_error(rig):
    mgr, root = rig
    mgr.current = _ClosedSession()
    out = json.loads(await tools.console_capture(
        session="s-1", name="a", **reserved()))
    assert out["error"] == "session s-1 is closed and its capture was discarded"
    assert not (root / SLUG).exists()
```

- [ ] **Step 5: Append the M14 compound evicted∧empty pin** (ordering matters: the
  eviction refusal must fire before the empty refusal):

```python
async def test_evicted_beats_empty_when_both_hold(rig):
    # M14: from=0, to=0 is BOTH evicted (oldest=16) and empty (to<=from).
    # The eviction refusal names the oldest retained byte; the empty refusal
    # does not — this pins the pre-check order.
    mgr, root = rig
    mgr.current = FakeSession(capacity=64)
    mgr.current.buffer.append(b"x" * 80)       # head=80, oldest=16
    out = json.loads(await tools.console_capture(
        session="s-1", name="a", from_cursor=0, to_cursor=0, **reserved()))
    assert "oldest retained byte 16" in out["error"]
    assert "empty window" not in out["error"]
```

- [ ] **Step 6: Append the M12 invalid-name pin.** The kit refuses a path-shaped
  name in `open_artifact`'s entry validation (R18, before any filesystem op) and the
  handler surfaces the named message verbatim (spec §5.7).

```python
async def test_an_invalid_name_is_refused_with_the_kits_named_message_verbatim(rig):
    # Reconstruct the middle clause from the kit's own regex — retyping the
    # pattern would drift (kit artifacts.py:903-907).
    from pare_worker_kit.artifacts import _NAME_RE
    mgr, root = rig
    mgr.current.buffer.append(b"abcd")
    out = json.loads(await tools.console_capture(
        session="s-1", name="a/b", **reserved()))
    expected = ("invalid artifact name 'a/b': must match "
                f"{_NAME_RE.pattern!r} -- one component, no separators "
                "and no traversal")
    assert out["error"] == expected
    assert not (root / SLUG).exists()
```

- [ ] **Step 7: Strengthen the wrap-race assertion (line 237 of the existing
  `test_a_wrap_landing_between_precheck_and_read_is_refused`).** Fixture: head=60,
  capacity=64, so the pre-check sees oldest=0 and passes; the scheduled append in
  `read()` lands 10 bytes → oldest=6, dropped=6. Change

```python
    assert "oldest retained" in out["error"]        # the eviction refusal, again
```
to
```python
    assert "oldest retained byte 6" in out["error"]  # names the advanced oldest
```

- [ ] **Step 8: Append the timing variant of `test_to_cursor_defaults_to_the_head_sampled_at_handler_start`.**
  An append landing between the head sample and the read must not extend a defaulted
  window: the artifact is the head sampled at handler start. If the handler ever
  dropped the explicit read limit, the artifact would be 9 bytes, not 5.

```python
async def test_a_defaulted_window_is_cut_at_the_head_sampled_before_the_read(
        tmp_path, monkeypatch):
    root = tmp_path / "bench-store"
    root.mkdir()
    (root / ".bench-store-id").write_text(SENTINEL + "\n")
    monkeypatch.setattr(tools, "CONFIG", Config(artifact_root=str(root)))

    class _FillingBuffer(CaptureBuffer):
        def __init__(self):
            super().__init__(capacity=64)
            self.append(b"first")           # head=5: the window to be cut
        def read(self, cursor, limit=None):
            self.append(b"more")            # head=9 after the head was sampled
            return super().read(cursor, limit)

    mgr = FakeManager()
    mgr.current = FakeSession()
    mgr.current.buffer = _FillingBuffer()
    monkeypatch.setattr(tools, "MANAGER", mgr)
    out = json.loads(await tools.console_capture(session="s-1", name="a", **reserved()))
    assert (root / SLUG / "a").read_bytes() == b"first"
    assert out["size"] == 5
```

- [ ] **Step 9: Run the file, then the suite**

Run: `cd /mnt/secondary/projects/pare-hardware-mcp && .venv/bin/python -m pytest tests/ -q`
Expected: **363 passed** (357 + six new; all pre-existing still green).

- [ ] **Step 10: Controller commits**

```bash
git add tests/unit/test_tools_capture.py
git commit -m "test: pin capture refusals — pre-check isolation, mid-handler close, no-such-session, evicted-over-empty, invalid name, window timing"
```

---

### Task 4: PARE — flaky live slug probe + workers.yaml re-read comment

**Repo root:** `/mnt/secondary/projects/PARE`

**Files:**
- Modify: `tests/test_project_slug_arcticbase.py:61-62`
- Modify: `workers.yaml` (between the `artifact_root:` and `artifact_drive_id:`
  lines of the `hardware` entry, ~136–137)

**Interfaces:**
- Consumes: `_create_workbench(slug)` (in the test file) — returns the HTTP status.
- Produces: nothing.

Ruling (ledger, from the diagnosis at the capture ledger lines 135–146): a 409 from
a repeated slug is acceptance-consistent — the slug WAS accepted, which is what the
test pins. A per-run random suffix is WRONG (defeats the purpose: a STABLE slug must
round-trip). Delete-then-create is rejected (a second daemon mid-test would break it,
and it changes what the probe measures).

- [ ] **Step 1: Accept 409 in the live probe** — in
  `tests/test_project_slug_arcticbase.py`, change

```python
    status = _create_workbench(slug)
    assert status == 201, f"ArcticBase rejected derived slug {slug!r} with {status}"
```
to
```python
    status = _create_workbench(slug)
    # 201: this run created it. 409: an earlier run of this test (or a concurrent
    # one) already created the workbench for this slug — the slug was ACCEPTED,
    # which is what the test pins. Same 409-as-success rule as ensure_workbench
    # (pare/arcticbase.py:110-124). A per-run random suffix would silence the
    # flake by defeating the purpose: a STABLE slug must round-trip.
    assert status in (201, 409), f"ArcticBase rejected derived slug {slug!r} with {status}"
```

- [ ] **Step 2: Add the RE-READ comment in `workers.yaml`.** Between

```yaml
    artifact_root: /mnt/bench-store
    artifact_drive_id: b2657680-9f16-4918-9195-ef3ba17da924
```

insert

```yaml
    # RE-READ FROM THE DRIVE at deploy time — `cat
    # /mnt/bench-store/.bench-store-id` — never typed from memory: a drive
    # swap must change this line and the drive's sentinel together
    # (tests/test_workers_yaml.py pins the pair).
```

  so the comment sits directly above `artifact_drive_id:`. Wording mirrors
  `tests/test_workers_yaml.py:74-77`.

- [ ] **Step 3: Verify the yaml still parses and the pins hold, then the suite**

Run: `cd /mnt/secondary/projects/PARE && .venv/bin/python -m pytest tests/test_workers_yaml.py tests/test_workers_yaml_hardware_artifact_fields.py tests/test_project_slug.py tests/test_project_slug_arcticbase.py -q`
Expected: the workers.yaml pins pass; the arcticbase file passes if the live service
is reachable at `127.0.0.1:2929`, else SKIPs (its `pytestmark`) — a skip is not a
failure.

Run: `.venv/bin/python -m pytest tests/ -q`
Expected: **2 failed / 646 passed / 7 skipped** — the 2 failures are the pre-existing
`risk_overrides` baseline, unchanged.

- [ ] **Step 4: Controller commits**

```bash
git add tests/test_project_slug_arcticbase.py workers.yaml
git commit -m "test: 409 is acceptance-consistent in the live slug probe; comment the drive-id re-read rule"
```

---

### Task 5: agent_core — error-probe coverage (two tests)

**Repo root:** `/mnt/secondary/projects/agent_core`

**Files:**
- Test: `tests/workers/test_risk_pool_artifacts.py` (append after the D41 section)

**Interfaces:**
- Consumes: the file's existing helpers `_Tool`, `_Listing`, `_pool_with_spec`,
  `_approval_send`, `_ctx`, `_fake_result`, `_audit_rows`; `WorkerSpec`,
  `ToolApprovalRegistry`; `uuid`, `json` (already imported at file top).
- Produces: nothing. Test-only commit on main — **no release, no pin bump**.

No RED step (ruling, ledger): both tests pin already-correct shipped behavior. They
must PASS now, and the mutation pass proves they fail when the guarded code breaks.

- [ ] **Step 1: Append the frida-shape success pin** (after the D41 block, with a
  section header in the file's `# ---` style):

```python
# frida-shape success payload: {"summary": ..., "error": "<str>"} is NOT a
# worker error — the "summary" not in payload guard (risk_pool.py:117) and the
# err truthiness
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_string_error_with_summary_is_a_success_passed_through(tmp_path):
    """A frida-style result payload carrying BOTH ``summary`` and a string
    ``error`` (isError=False — script diagnostics, not failure) must pass the
    RAW result to the model and audit ``ok``.

    Pins the ``"summary" not in payload`` guard in
    ``_worker_error_message`` (risk_pool.py:117): without it, the string
    branch fires and a healthy run is audited ``error`` with the script's own
    stderr. The falsy half (``{"error": ""}``) pins the ``and err``
    truthiness: ``""`` is not an error, and the audit's ``is not None`` check
    would otherwise turn it into one.
    """
    drive = str(uuid.uuid4())
    spec = WorkerSpec(
        name="frida",
        transport="streamable_http",
        endpoint="http://100.97.133.126:9101/mcp",
        risk_default="low",
        artifact_root="/mnt/bench-store",
        artifact_drive_id=drive,
        artifact_host="100.97.133.126",
    )
    reg = ToolApprovalRegistry()
    send, sent = _approval_send(reg)
    pool = _pool_with_spec(spec, _Listing([_Tool("execute_script", tier="low", produces="result")]),
                           reg=reg, audit_dir=tmp_path, send=send)
    await pool.list_tools("frida")
    ctx = _ctx(project_slug="bench-slug-abc123")
    raw_text = json.dumps({"summary": "script finished",
                           "error": "Traceback (most recent call last): KeyError('x')"})
    stable_result = _fake_result(raw_text)
    async def _stub(*a, **kw): return stable_result
    pool._inner.call_tool = _stub
    result = await pool.call_tool("frida", "execute_script", {}, ctx=ctx)
    assert result is stable_result          # raw pass-through
    assert result.isError is False
    rows = _audit_rows(tmp_path)
    assert rows[-1]["outcome"] == "ok"
    # Falsy half: an empty-string error is not an error either.
    raw2 = json.dumps({"summary": "ok", "error": ""})
    stable2 = _fake_result(raw2)
    async def _stub2(*a, **kw): return stable2
    pool._inner.call_tool = _stub2
    result2 = await pool.call_tool("frida", "execute_script", {}, ctx=ctx)
    assert result2 is stable2
    rows = _audit_rows(tmp_path)
    assert rows[-1]["outcome"] == "ok"
```

  Why a `produces="result"` tool: `spec = slug = None` unless
  `produces == PRODUCES_ARTIFACT` (risk_pool.py:465-467), so no pre-gate and no
  descriptor extraction run on this path — the only gate the payload faces is the
  error probe, which is exactly what the test isolates.

- [ ] **Step 2: Append the 500-char audit-bound pin**:

```python
@pytest.mark.asyncio
async def test_string_error_audit_detail_is_truncated_to_500_chars(tmp_path):
    """``err[:500]`` (risk_pool.py:118) was never exercised beyond the no-op:
    a >500-char string error must land in the audit detail at exactly 500
    chars — the bound that keeps one runaway worker message from bloating
    every audit row.
    """
    drive = str(uuid.uuid4())
    spec = WorkerSpec(
        name="hw",
        transport="streamable_http",
        endpoint="http://100.97.133.126:9101/mcp",
        risk_default="low",
        artifact_root="/mnt/bench-store",
        artifact_drive_id=drive,
        artifact_host="100.97.133.126",
    )
    reg = ToolApprovalRegistry()
    send, sent = _approval_send(reg)
    pool = _pool_with_spec(spec, _Listing([_Tool("console_capture", tier="low", produces="artifact")]),
                           reg=reg, audit_dir=tmp_path, send=send)
    await pool.list_tools("hw")
    ctx = _ctx(project_slug="bench-slug-abc123")
    long_msg = "E" * 501
    stable_result = _fake_result(json.dumps({"error": long_msg}))
    async def _stub(*a, **kw): return stable_result
    pool._inner.call_tool = _stub
    result = await pool.call_tool("hw", "console_capture",
                                  {"session": "s1", "name": "wbench-test"}, ctx=ctx)
    assert result is stable_result
    rows = _audit_rows(tmp_path)
    assert rows[-1]["outcome"] == "error"
    assert rows[-1]["detail"] == "E" * 500
    assert len(rows[-1]["detail"]) == 500
```

  (detail is exactly `worker_err` on this path: `is_error` True skips descriptor
  validation, so nothing appends to the detail — risk_pool.py:663-712.)

- [ ] **Step 3: Run the file, then the suite**

Run: `cd /mnt/secondary/projects/agent_core && .venv/bin/python -m pytest tests/workers/test_risk_pool_artifacts.py -q`
Expected: all pass (the two new pins pass — they pin shipped behavior).

Run: `.venv/bin/python -m pytest tests/ -q`
Expected: **1130 passed** (1128 + 2).

- [ ] **Step 4: Controller commits**

```bash
git add tests/workers/test_risk_pool_artifacts.py
git commit -m "test: pin the error probe's summary guard, falsy err, and 500-char audit bound"
```

---

## Final phase (after T1–T5 land)

1. **Whole-branch review** — `reviewer` subagent over the three per-repo diff ranges:
   hw `24f9f56..HEAD`, PARE `811094f..HEAD`, agent_core `0f3da71..HEAD` (diff files,
   not git commands in its context), plus the ledger's deferred-minor/parked lines.
2. **Mutation pass** — `mutator` subagent on the new pins: T3's six rules (pre-check
   isolation, mid-handler close, no-such-session, evicted-over-empty ordering,
   invalid-name verbatim, window timing) and T5's three rules (summary guard, falsy
   err, 500 bound) — one targeted mutant per rule; surviving mutants go to the
   reviewer (ruling, ledger: T5 joined the mutation pass because it has no RED).
3. **Ledger + handoff update** — mark the backlog items closed in
   `.superpowers/handoff-2026-10-16.md`; record next round (older family
   N5/N6/minor-18/marker=None, then udev mount-on-appear, then TUI findings
   #2–#5) with a fresh-session handoff prompt.
4. **Operator handoff** — the exact unpushed list (PARE: `811094f` + T4; hw: plan
   doc + T1–T3; agent_core: T5). No push, no merge.
