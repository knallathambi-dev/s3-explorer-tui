from __future__ import annotations

from dataclasses import dataclass

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Checkbox, Static


@dataclass(slots=True)
class DeleteDecision:
    confirmed: bool
    skip_session_confirmations: bool


class DeleteConfirmDialog(ModalScreen[DeleteDecision]):
    CSS = """
    DeleteConfirmDialog {
        align: center middle;
    }

    #delete-dialog {
        width: 90;
        max-width: 90%;
        border: round $error;
        background: $panel;
        padding: 1 2;
    }

    #delete-actions {
        height: auto;
        align-horizontal: right;
    }
    """

    BINDINGS = [("escape", "cancel", "Cancel")]

    def __init__(self, bucket: str, key: str):
        super().__init__()
        self.bucket = bucket
        self.key = key

    def compose(self) -> ComposeResult:
        with Vertical(id="delete-dialog"):
            yield Static("Delete object?")
            yield Static(f"{self.bucket}/{self.key}")
            yield Checkbox("Skip delete confirmations for this session", id="skip-delete")
            with Vertical(id="delete-actions"):
                yield Button("Cancel", id="cancel")
                yield Button("Delete", variant="error", id="confirm")

    def action_cancel(self) -> None:
        self.dismiss(DeleteDecision(confirmed=False, skip_session_confirmations=False))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "confirm":
            skip = self.query_one("#skip-delete", Checkbox).value
            self.dismiss(DeleteDecision(confirmed=True, skip_session_confirmations=skip))
            return
        self.dismiss(DeleteDecision(confirmed=False, skip_session_confirmations=False))
