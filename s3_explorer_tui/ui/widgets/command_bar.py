from __future__ import annotations

from textual.widgets import Input


class CommandBar(Input):
    """Command input widget placeholder for posting-style command actions."""

    def __init__(self) -> None:
        super().__init__(placeholder="Type command...", id="command-bar")
        self.display = False

    def open(self) -> None:
        self.display = True
        self.focus()

    def close(self) -> None:
        self.value = ""
        self.display = False
