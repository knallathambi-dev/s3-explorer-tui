from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Static


class DownloadDialog(ModalScreen[str | None]):
    CSS = """
    DownloadDialog {
        align: center middle;
    }

    #download-dialog {
        width: 90;
        max-width: 90%;
        border: round $primary;
        background: $panel;
        padding: 1 2;
    }

    #download-actions {
        height: auto;
        align-horizontal: right;
    }
    """

    BINDINGS = [("escape", "cancel", "Cancel")]

    def __init__(self, bucket: str, key: str, default_path: str):
        super().__init__()
        self.bucket = bucket
        self.key = key
        self.default_path = default_path

    def compose(self) -> ComposeResult:
        with Vertical(id="download-dialog"):
            yield Static(f"Download object:\n{self.bucket}/{self.key}")
            yield Input(value=self.default_path, id="download-path")
            with Vertical(id="download-actions"):
                yield Button("Cancel", id="cancel")
                yield Button("Download", variant="primary", id="confirm")

    def on_mount(self) -> None:
        self.query_one("#download-path", Input).focus()

    def action_cancel(self) -> None:
        self.dismiss(None)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "download-path":
            self._confirm()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "confirm":
            self._confirm()
            return
        self.dismiss(None)

    def _confirm(self) -> None:
        value = self.query_one("#download-path", Input).value.strip()
        self.dismiss(value if value else None)
