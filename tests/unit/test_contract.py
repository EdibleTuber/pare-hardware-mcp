"""The contract is the one module PARE's CI imports on a runner with no Pi
attached, so it must not reach hardware at import time."""
from __future__ import annotations

import subprocess
import sys

from pare_worker_kit import (PRODUCES_ARTIFACT, PRODUCES_RESULT,
                              VALID_PRODUCES, VALID_RISK_TIERS)

from pare_hardware_mcp.contract import CONTRACT_VERSION, TOOL_SPECS

EXPECTED = {
    "list_devices", "bench_status", "console_detect_baud",
    "console_detect_baud_cycling", "console_open",
    "console_read", "console_capture", "console_send", "console_status",
    "console_close", "power_status", "power_set", "power_cycle",
}


def test_the_contract_declares_exactly_the_phase_1_surface():
    assert {s.name for s in TOOL_SPECS} == EXPECTED


def test_no_tool_name_carries_the_worker_prefix():
    # tool_factory prefixes with the workers.yaml key, so a name written
    # `hardware_console_send` here dispatches as hardware_hardware_console_send
    # and the operator pin silently matches nothing.
    for spec in TOOL_SPECS:
        assert not spec.name.startswith("hardware_"), spec.name


def test_every_tool_advertises_a_valid_tier_and_a_known_produces():
    for spec in TOOL_SPECS:
        assert spec.risk_tier in VALID_RISK_TIERS, spec.name
        assert spec.produces in VALID_PRODUCES, spec.name


def test_console_capture_is_the_only_artifact_producer():
    # The first produces=artifact tool in the fleet. Everything else returns
    # model-consumed results; the artifact channel is the descriptor, nothing else.
    for spec in TOOL_SPECS:
        want = PRODUCES_ARTIFACT if spec.name == "console_capture" else PRODUCES_RESULT
        assert spec.produces == want, spec.name


def test_console_capture_declares_the_reserved_artifact_args():
    # Parent §10 Risk-1 mitigation, pinned on the contract document: an author who
    # does not know a name is reserved fails the build. Via the kit constants,
    # not literals (anti-rot).
    from pare_worker_kit import RESERVED_SLUG_ARG, RESERVED_DRIVE_ID_ARG
    spec = next(s for s in TOOL_SPECS if s.name == "console_capture")
    props = spec.input_schema["properties"]
    assert RESERVED_SLUG_ARG in props
    assert RESERVED_DRIVE_ID_ARG in props


# console_detect_baud_cycling is pinned high because it cycles power to a live
# bench target -- the same reason as the relay tools, not because it is a
# detection tool (console_detect_baud, which never cycles, stays low).
_HIGH = {"console_send", "console_detect_baud_cycling",
         "power_status", "power_set", "power_cycle"}


def test_send_is_high_and_open_is_medium_and_the_rest_are_low():
    tiers = {s.name: s.risk_tier for s in TOOL_SPECS}
    for name in _HIGH:
        assert tiers[name] == "high", name
    assert tiers["console_open"] == "medium"
    for name in EXPECTED - _HIGH - {"console_open"}:
        assert tiers[name] == "low", name


def test_the_cycling_detector_is_high_and_the_passive_one_stays_low():
    """The distinction that matters: cycling power is the high-tier act, not
    detecting a baud rate. A pin that lumped them together would either gate
    the passive scan needlessly or leave the power cycle ungated."""
    tiers = {s.name: s.risk_tier for s in TOOL_SPECS}
    assert tiers["console_detect_baud_cycling"] == "high"
    assert tiers["console_detect_baud"] == "low"


def test_power_tools_are_pinned_high():
    tiers = {s.name: s.risk_tier for s in TOOL_SPECS}
    for name in ("power_status", "power_set", "power_cycle"):
        assert tiers[name] == "high", name


def test_the_contract_imports_without_pyserial():
    # PARE's CI imports this on a runner to validate risk pins. If the contract
    # pulls in pyserial (or anything that opens a device) that import fails and
    # the pin check silently degrades to "unchecked".
    code = (
        "import sys; sys.modules['serial'] = None;"
        "import pare_hardware_mcp.contract as c; print(len(c.TOOL_SPECS))"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert int(out.stdout.strip()) == len(EXPECTED)


def test_contract_version_is_declared():
    assert CONTRACT_VERSION >= 1


def test_console_read_states_its_payload_bound_in_the_description():
    # A model that cannot see the ceiling asks for the whole buffer and gets a
    # silently truncated answer. Asserted against the constants tools.py
    # enforces, not against literals, so the two cannot drift apart.
    from pare_hardware_mcp.ringbuffer import DEFAULT_READ_LIMIT, MAX_READ_LIMIT
    spec = next(s for s in TOOL_SPECS if s.name == "console_read")
    assert str(DEFAULT_READ_LIMIT) in spec.description
    assert str(MAX_READ_LIMIT) in spec.description


def test_console_capture_input_schema_has_no_required_list_and_null_to_cursor():
    # F6: the wire schema is FastMCP-derived from the handler signature
    # (tools.py console_capture: `to_cursor: int | None = None`), so the contract
    # document must say integer-OR-null — an explicit null is legal on the wire.
    # The "no required list" constraint from the plan text is pinned here, not
    # only in prose.
    spec = next(s for s in TOOL_SPECS if s.name == "console_capture")
    assert "required" not in spec.input_schema
    assert spec.input_schema["properties"]["to_cursor"]["type"] == ["integer", "null"]
