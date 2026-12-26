"""Receiving and recording OSC, driven through a real MCP client and a real socket.

Until 2026-12-26 ``start_osc_server`` reported success but its UDP dispatcher had no
default handler, so every datagram was dropped and the buffer tools always returned
nothing. ``osc_recorder_manager("start_recording")`` likewise reported success without
capturing anything. Both survived because no test ever sent a message to the server.
"""

import asyncio
import socket

import pytest
from fastmcp import Client
from pythonosc.udp_client import SimpleUDPClient

from oscmcp import mcp_server
from oscmcp.server import server

HOST = "127.0.0.1"


def _free_udp_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind((HOST, 0))
        return s.getsockname()[1]


async def _call(client, name, **args):
    return (await client.call_tool(name, args)).data


async def _wait_for_total(client, port, total):
    """Poll until the server has buffered `total` messages (UDP delivery is async)."""
    for _ in range(50):
        stats = (await _call(client, "get_osc_server_stats", port=port))["stats"]
        if stats["total_messages"] >= total:
            return
        await asyncio.sleep(0.05)
    pytest.fail(f"expected {total} buffered messages, got {stats['total_messages']}")


@pytest.fixture
async def osc():
    """A running start_osc_server instance: (mcp client, port, udp sender)."""
    port = _free_udp_port()
    mcp_server.osc_recordings.clear()
    async with Client(server) as client:
        started = await _call(client, "start_osc_server", port=port, address=HOST)
        assert started["status"] == "success"
        try:
            yield client, port, SimpleUDPClient(HOST, port)
        finally:
            await _call(client, "stop_osc_server", port=port)
            mcp_server.osc_recordings.clear()


async def test_udp_messages_reach_the_buffer(osc):
    client, port, sender = osc
    sender.send_message("/fader/1", 0.5)
    sender.send_message("/fader/2", [1, "two"])
    await _wait_for_total(client, port, 2)

    received = await _call(client, "get_received_messages", port=port)
    assert {m["address"]: m["args"] for m in received["messages"]} == {"/fader/1": [0.5], "/fader/2": [1, "two"]}

    latest = await _call(client, "get_latest_message", port=port, address_pattern="/fader/1")
    assert latest["message"]["args"] == [0.5]


async def test_recorder_captures_only_between_start_and_stop(osc):
    client, port, sender = osc
    sender.send_message("/before", 0)
    await _wait_for_total(client, port, 1)

    await _call(client, "osc_recorder_manager", operation="start_recording", recording_name="take", port=port)
    sender.send_message("/during", 1)
    sender.send_message("/during", 2)
    await _wait_for_total(client, port, 3)
    stopped = await _call(client, "osc_recorder_manager", operation="stop_recording", recording_name="take")
    assert stopped["message_count"] == 2

    sender.send_message("/after", 3)
    await _wait_for_total(client, port, 4)
    info = await _call(client, "osc_recorder_manager", operation="get_recording_info", recording_name="take")
    assert info["message_count"] == 2
    assert info["addresses"] == ["/during"]
    assert [m["args"] for m in mcp_server.osc_recordings["take"]] == [[1], [2]]


async def test_recorder_honours_address_filter(osc):
    client, port, sender = osc
    await _call(
        client,
        "osc_recorder_manager",
        operation="start_recording",
        recording_name="filtered",
        port=port,
        filter_address="/keep",
    )
    sender.send_message("/keep/1", 1)
    sender.send_message("/drop/1", 1)
    await _wait_for_total(client, port, 2)
    stopped = await _call(client, "osc_recorder_manager", operation="stop_recording", recording_name="filtered")
    assert stopped["message_count"] == 1


async def test_restarting_or_deleting_a_recording_detaches_the_old_capture(osc):
    client, port, sender = osc
    for _ in range(2):
        await _call(client, "osc_recorder_manager", operation="start_recording", recording_name="take", port=port)
    sender.send_message("/once", 1)
    await _wait_for_total(client, port, 1)
    assert len(mcp_server.osc_recordings["take"]) == 1

    await _call(client, "osc_recorder_manager", operation="delete_recording", recording_name="take")
    sender.send_message("/gone", 1)
    await _wait_for_total(client, port, 2)
    listed = await _call(client, "osc_recorder_manager", operation="list_recordings")
    assert listed["recordings"] == []


async def test_stop_recording_twice_is_an_error(osc):
    client, port, _ = osc
    await _call(client, "osc_recorder_manager", operation="start_recording", recording_name="take", port=port)
    first = await _call(client, "osc_recorder_manager", operation="stop_recording", recording_name="take")
    second = await _call(client, "osc_recorder_manager", operation="stop_recording", recording_name="take")
    assert (first["status"], second["status"]) == ("success", "error")


async def test_get_midi_ports_passes_client_output_validation(monkeypatch):
    """Was annotated dict[str, list[str]] while returning a "status" string (BUG-105 pattern)."""
    monkeypatch.setattr("oscmcp.apps.midi_tools.mido.get_input_names", lambda: ["In 1"])
    monkeypatch.setattr("oscmcp.apps.midi_tools.mido.get_output_names", lambda: ["Out 1"])
    async with Client(server) as client:
        assert await _call(client, "get_midi_ports") == {"status": "success", "inputs": ["In 1"], "outputs": ["Out 1"]}
