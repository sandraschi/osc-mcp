"""Timed playback of recorded OSC messages."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

# Pause between loop passes, so a very short recording cannot flood the target.
LOOP_GAP_SECONDS = 0.05


class Playback:
    """Sends a recording with its original timing divided by `speed`."""

    def __init__(
        self,
        messages: list[dict[str, Any]],
        send: Callable[[str, list[Any]], Awaitable[dict[str, Any]]],
        speed: float = 1.0,
        loop: bool = False,
    ):
        self._messages = list(messages)
        self._send = send
        self._speed = speed
        self._loop = loop
        self._task: asyncio.Task | None = None
        self.messages_sent = 0
        self.error: str | None = None

    async def run(self) -> None:
        """Play once, or until cancelled when looping. A failed send ends playback and sets `error`."""
        clock = asyncio.get_running_loop().time
        first = self._messages[0]["timestamp"]
        while True:
            pass_start = clock()
            for message in self._messages:
                due = pass_start + (message["timestamp"] - first) / self._speed
                await asyncio.sleep(max(0.0, due - clock()))
                result = await self._send(message["address"], message["args"])
                if result["status"] != "success":
                    self.error = result.get("message", "send failed")
                    return
                self.messages_sent += 1
            if not self._loop:
                return
            await asyncio.sleep(LOOP_GAP_SECONDS)

    def start(self) -> None:
        """Run in the background."""
        self._task = asyncio.create_task(self.run())

    async def stop(self) -> None:
        """Cancel background playback and wait until it has ended."""
        if self._task:
            self._task.cancel()
            await asyncio.wait([self._task])
