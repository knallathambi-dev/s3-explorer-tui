from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Static


class UploadDialog(ModalScreen[tuple[str, str] | None]):
    CSS = """
    UploadDialog {
        align: center middle;
    }

    #upload-dialog {
        width: 90;
        max-width: 90%;
        border: round $primary;
        background: $panel;
        padding: 1 2;
    }

    #upload-actions {
        height: auto;
        align-horizontal: right;
    }
    """

    BINDINGS = [("escape", "cancel", "Cancel")]

    def __init__(self, bucket: str, default_key: str):
        super().__init__()
        self.bucket = bucket
        self.default_key = default_key

    def compose(self) -> ComposeResult:
        with Vertical(id="upload-dialog"):
            yield Static(f"Upload to bucket: {self.bucket}")
            yield Static("Local source path")
            yield Input(placeholder="/path/to/local/file", id="upload-source")
            yield Static("Target object key")
            yield Input(value=self.default_key, id="upload-key")
            with Vertical(id="upload-actions"):
                yield Button("Cancel", id="cancel")
                yield Button("Upload", variant="primary", id="confirm")

    def on_mount(self) -> None:
        self.query_one("#upload-source", Input).focus()

    def action_cancel(self) -> None:
        self.dismiss(None)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "confirm":
            self._confirm()
            return
        self.dismiss(None)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id in {"upload-source", "upload-key"}:
            self._confirm()

    def _confirm(self) -> None:
        source = self.query_one("#upload-source", Input).value.strip()
        key = self.query_one("#upload-key", Input).value.strip()
        if source and key:
            self.dismiss((source, key))
            return
        self.dismiss(None)
