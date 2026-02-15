from __future__ import annotations

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Footer, Header, ListItem, ListView, Static

from ...config import AppConfig


class ProfileScreen(Screen[None]):
    BINDINGS = [
        ("enter", "select_profile", "Select"),
        ("n", "new_profile", "New Profile"),
    ]

    def __init__(self, config: AppConfig):
        super().__init__()
        self.config = config

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Static("Select a MinIO profile (press n to create one in config file).", id="profile-hint")
        yield ListView(id="profiles")
        yield Footer()

    def on_mount(self) -> None:
        list_view = self.query_one("#profiles", ListView)
        list_view.clear()

        if not self.config.profiles:
            list_view.append(ListItem(Static("No profiles found in config."), id="profile-empty"))
            return

        for name in sorted(self.config.profiles):
            marker = "* " if name == self.config.active_profile else "  "
            list_view.append(ListItem(Static(f"{marker}{name}"), id=f"profile-{name}"))
        list_view.index = 0
        list_view.focus()

    def action_select_profile(self) -> None:
        list_view = self.query_one("#profiles", ListView)
        if list_view.index is None:
            return
        selected = list_view.children[list_view.index]
        if not selected.id or not selected.id.startswith("profile-"):
            return
        profile_name = selected.id.removeprefix("profile-")
        if profile_name in self.config.profiles:
            self.app.open_explorer(profile_name)  # type: ignore[attr-defined]

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        item = event.item
        if not item.id or not item.id.startswith("profile-"):
            return
        profile_name = item.id.removeprefix("profile-")
        if profile_name in self.config.profiles:
            self.app.open_explorer(profile_name)  # type: ignore[attr-defined]

    def action_new_profile(self) -> None:
        self.notify(
            "Create/edit profiles in ~/.config/s3-explorer-tui/config.toml, then restart.",
            title="Profile creation",
            severity="information",
        )
