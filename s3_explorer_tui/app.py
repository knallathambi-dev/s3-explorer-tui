from __future__ import annotations

from textual.app import App

from .config import AppConfig, ConfigError, load_config, save_config, set_active_profile
from .ui.screens.explorer_screen import ExplorerScreen
from .ui.screens.profile_screen import ProfileScreen


class S3ExplorerApp(App[None]):
    CSS = """
    #explorer-layout {
        height: 1fr;
    }

    #bucket-pane {
        width: 34%;
        border: solid $primary;
        padding: 1;
    }

    #object-pane {
        width: 66%;
        border: solid $accent;
        padding: 1;
    }

    #object-table {
        height: 1fr;
    }

    #details-view {
        height: 14;
        border: round $secondary;
        padding: 1;
        overflow-y: auto;
    }

    #profile-banner {
        background: $surface;
        color: $text;
        padding: 0 1;
    }
    """

    BINDINGS = [
        ("q", "quit", "Quit"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.config_data: AppConfig = AppConfig()

    def on_mount(self) -> None:
        try:
            self.config_data = load_config()
        except ConfigError as exc:
            self.notify(f"Config error: {exc}", severity="error")
            self.config_data = AppConfig()
        self.push_screen(ProfileScreen(self.config_data))

    def open_explorer(self, profile_name: str) -> None:
        profile = self.config_data.profiles.get(profile_name)
        if not profile:
            self.notify(f"Unknown profile: {profile_name}", severity="error")
            return

        try:
            set_active_profile(self.config_data, profile_name)
            save_config(self.config_data)
        except ConfigError as exc:
            self.notify(str(exc), severity="error")

        self.push_screen(ExplorerScreen(profile))
