"""osc_recorder_manager playback: target, speed and loop must do what they claim.

Playback used to send every message at once to 127.0.0.1:10001 and echo the requested
playback_speed/loop back as if they had been applied.
"""

import asyncio
import socket
import time

import pytest

from oscmcp import mcp_server
from oscmcp.mcp_server import osc_recorder_manager
from oscmcp.osc.server import OSCServer

HOST = "127.0.0.1"


@pytest.fixture
async def target():
    """An OSC receiver, with a 0.4 s three-message recording called "take" to play at it."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind((HOST, 0))
        port = s.getsockname()[1]
    receiver = OSCServer(HOST, port)
    await receiver.start()
    mcp_server.osc_recordings["take"] = [
        {"address": "/n", "args": [i], "timestamp": 1000.0 + offset} for i, offset in enumerate((0.0, 0.2, 0.4))
    ]
    try:
        yield receiver
    finally:
        await osc_recorder_manager("delete_recording", recording_name="take")
        await receiver.stop()


async def _play(receiver, **kwargs):
    return await osc_recorder_manager("playback_recording", recording_name="take", port=receiver.port, **kwargs)


def _received(receiver):
    return [m["args"][0] for m in reversed(receiver.get_received_messages())]


@pytest.mark.parametrize("speed,expected", [(1.0, 0.4), (2.0, 0.2), (0.5, 0.8)])
async def test_playback_keeps_recorded_timing_scaled_by_speed(target, speed, expected):
    started = time.perf_counter()
    result = await _play(target, playback_speed=speed)
    elapsed = time.perf_counter() - started
    await asyncio.sleep(0.05)

    assert (result["status"], result["messages_sent"]) == ("success", 3)
    assert _received(target) == [0, 1, 2]
    assert expected - 0.05 <= elapsed <= expected + 0.25


async def test_loop_repeats_until_stop_playback(target):
    result = await _play(target, playback_speed=10, loop=True)
    assert result["looping"] is True
    await asyncio.sleep(0.5)

    stopped = await osc_recorder_manager("stop_playback", recording_name="take")
    assert stopped["status"] == "success"
    assert stopped["messages_sent"] > 3
    await asyncio.sleep(0.05)
    count = len(_received(target))
    assert _received(target)[:4] == [0, 1, 2, 0]
    await asyncio.sleep(0.3)
    assert len(_received(target)) == count, "still sending after stop_playback"


async def test_deleting_a_looping_recording_stops_it(target):
    await _play(target, playback_speed=10, loop=True)
    await osc_recorder_manager("delete_recording", recording_name="take")
    await asyncio.sleep(0.05)
    count = len(_received(target))
    await asyncio.sleep(0.3)
    assert len(_received(target)) == count


async def test_stop_playback_without_a_loop_is_an_error(target):
    assert (await osc_recorder_manager("stop_playback", recording_name="take"))["status"] == "error"


@pytest.mark.parametrize("speed", [0, -1, float("nan"), float("inf")])
async def test_invalid_speed_is_rejected(target, speed):
    assert (await _play(target, playback_speed=speed))["status"] == "error"
    assert _received(target) == []


async def test_send_failure_is_reported(target):
    mcp_server.osc_recordings["take"][1]["args"] = [object()]
    result = await _play(target, playback_speed=10)
    assert (result["status"], result["messages_sent"]) == ("error", 1)
