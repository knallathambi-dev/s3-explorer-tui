from __future__ import annotations

import asyncio
from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import DataTable, Footer, Header, Input, ListItem, ListView, Static

from ...models import ObjectItem, Profile
from ...s3_client import S3ClientAdapter, S3ExplorerError, format_dt
from ..dialogs.delete_confirm_dialog import DeleteConfirmDialog, DeleteDecision
from ..dialogs.download_dialog import DownloadDialog
from ..dialogs.upload_dialog import UploadDialog


class ExplorerScreen(Screen[None]):
    BINDINGS = [
        ("r", "refresh", "Refresh"),
        ("/", "focus_prefix", "Prefix"),
        ("l", "load_more", "Load More"),
        ("d", "download", "Download"),
        ("u", "upload", "Upload"),
        ("x", "delete", "Delete"),
        ("escape", "back", "Profiles"),
    ]

    def __init__(self, profile: Profile):
        super().__init__()
        self.profile = profile
        self.client = S3ClientAdapter(profile)
        self.selected_bucket: str | None = None
        self.selected_key: str | None = None
        self.object_rows: dict[str, ObjectItem] = {}
        self.next_token: str | None = None
        self.skip_delete_confirmations = False

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Static(
            f"Profile: {self.profile.name} | Endpoint: {self.profile.url} | TLS verify: {self.profile.verify_tls}",
            id="profile-banner",
        )
        with Horizontal(id="explorer-layout"):
            with Vertical(id="bucket-pane"):
                yield Static("Buckets")
                yield ListView(id="bucket-list")
            with Vertical(id="object-pane"):
                yield Input(placeholder="Prefix filter", id="prefix-input")
                table = DataTable(id="object-table")
                table.cursor_type = "row"
                yield table
                yield Static("Load more: available", id="pagination-status")
                yield Static("Select an object to view metadata and preview.", id="details-view")
        yield Footer()

    async def on_mount(self) -> None:
        table = self.query_one("#object-table", DataTable)
        table.add_columns("Key", "Size", "Last Modified")
        self._update_pagination_status()
        await self._load_buckets()

    async def _load_buckets(self) -> None:
        list_view = self.query_one("#bucket-list", ListView)
        list_view.clear()
        try:
            buckets = await asyncio.to_thread(self.client.list_buckets)
        except S3ExplorerError as exc:
            self.notify(str(exc), severity="error")
            return

        if not buckets:
            list_view.append(ListItem(Static("No buckets found."), id="bucket-empty"))
            return

        for bucket in buckets:
            list_view.append(ListItem(Static(bucket.name), id=f"bucket-{bucket.name}"))
        list_view.index = 0
        self.selected_bucket = buckets[0].name
        await self._load_objects(reset=True)

    async def _load_objects(self, reset: bool = False) -> None:
        if not self.selected_bucket:
            return

        table = self.query_one("#object-table", DataTable)
        prefix = self.query_one("#prefix-input", Input).value.strip()
        token = None if reset else self.next_token

        if reset:
            table.clear()
            self.object_rows.clear()
            self.selected_key = None

        try:
            objects, next_token = await asyncio.to_thread(
                self.client.list_objects,
                self.selected_bucket,
                prefix,
                token,
            )
        except S3ExplorerError as exc:
            self.notify(str(exc), severity="error")
            return

        for item in objects:
            self.object_rows[item.key] = item
            table.add_row(item.key, str(item.size), format_dt(item.last_modified), key=item.key)

        self.next_token = next_token
        self._update_pagination_status()
        if not objects and reset:
            self.query_one("#details-view", Static).update("No objects match this prefix.")

    async def _show_selected_object(self, key: str) -> None:
        if not self.selected_bucket:
            return

        self.selected_key = key
        details_view = self.query_one("#details-view", Static)
        try:
            details = await asyncio.to_thread(self.client.head_object, self.selected_bucket, key)
            preview = await asyncio.to_thread(self.client.get_text_preview, self.selected_bucket, key)
        except S3ExplorerError as exc:
            self.notify(str(exc), severity="error")
            return

        if isinstance(preview, bytes):
            preview_text = "binary preview unavailable"
        else:
            preview_text = preview[:800]

        metadata_lines = "\n".join(f"{k}: {v}" for k, v in details.metadata.items()) or "-"
        details_view.update(
            "\n".join(
                [
                    f"Bucket: {details.bucket}",
                    f"Key: {details.key}",
                    f"Size: {details.size}",
                    f"Type: {details.content_type or '-'}",
                    f"ETag: {details.etag or '-'}",
                    f"Modified: {format_dt(details.last_modified)}",
                    f"Storage: {details.storage_class or '-'}",
                    "Metadata:",
                    metadata_lines,
                    "",
                    "Preview:",
                    preview_text,
                ]
            )
        )

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "prefix-input":
            await self._load_objects(reset=True)

    async def on_list_view_selected(self, event: ListView.Selected) -> None:
        item = event.item
        if item.id and item.id.startswith("bucket-"):
            self.selected_bucket = item.id.removeprefix("bucket-")
            await self._load_objects(reset=True)

    async def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        row_key = str(event.row_key.value)
        await self._show_selected_object(row_key)

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        if event.row_key is not None:
            self.selected_key = str(event.row_key.value)

    async def action_refresh(self) -> None:
        await self._load_buckets()

    def action_focus_prefix(self) -> None:
        self.query_one("#prefix-input", Input).focus()

    async def action_load_more(self) -> None:
        if not self.selected_bucket:
            self.notify("Select a bucket first.", severity="warning")
            return
        if not self.next_token:
            self.notify("No more objects to load.", severity="information")
            return
        await self._load_objects(reset=False)

    def action_download(self) -> None:
        if not self.selected_bucket or not self.selected_key:
            self.notify("Select an object first.", severity="warning")
            return
        default_path = str(Path.cwd() / Path(self.selected_key).name)
        self.app.push_screen(
            DownloadDialog(self.selected_bucket, self.selected_key, default_path),
            self._on_download_dialog_closed,
        )

    def action_upload(self) -> None:
        if not self.selected_bucket:
            self.notify("Select a bucket first.", severity="warning")
            return

        prefix = self.query_one("#prefix-input", Input).value.strip()
        default_key = f"{prefix.rstrip('/')}/" if prefix else ""
        self.app.push_screen(
            UploadDialog(self.selected_bucket, default_key),
            self._on_upload_dialog_closed,
        )

    def action_delete(self) -> None:
        if not self.selected_bucket or not self.selected_key:
            self.notify("Select an object first.", severity="warning")
            return
        if self.skip_delete_confirmations:
            asyncio.create_task(self._delete_selected_object())
            return

        self.app.push_screen(
            DeleteConfirmDialog(self.selected_bucket, self.selected_key),
            self._on_delete_dialog_closed,
        )

    def action_back(self) -> None:
        self.app.pop_screen()

    def _on_download_dialog_closed(self, destination: str | None) -> None:
        if not destination:
            return
        asyncio.create_task(self._download_selected_object(destination))

    def _on_upload_dialog_closed(self, payload: tuple[str, str] | None) -> None:
        if not payload:
            return
        source_path, target_key = payload
        asyncio.create_task(self._upload_object(source_path, target_key))

    def _on_delete_dialog_closed(self, decision: DeleteDecision | None) -> None:
        if not decision or not decision.confirmed:
            return
        if decision.skip_session_confirmations:
            self.skip_delete_confirmations = True
        asyncio.create_task(self._delete_selected_object())

    async def _download_selected_object(self, destination: str) -> None:
        if not self.selected_bucket or not self.selected_key:
            return
        try:
            await asyncio.to_thread(
                self.client.download_object,
                self.selected_bucket,
                self.selected_key,
                destination,
            )
        except S3ExplorerError as exc:
            self.notify(str(exc), severity="error")
            return

        self.notify(f"Downloaded to {destination}", severity="information")

    async def _upload_object(self, source_path: str, target_key: str) -> None:
        if not self.selected_bucket:
            return
        try:
            await asyncio.to_thread(
                self.client.upload_file,
                self.selected_bucket,
                target_key,
                source_path,
            )
        except S3ExplorerError as exc:
            self.notify(str(exc), severity="error")
            return

        self.notify(f"Uploaded {source_path} to {self.selected_bucket}/{target_key}", severity="information")
        await self._load_objects(reset=True)

    async def _delete_selected_object(self) -> None:
        if not self.selected_bucket or not self.selected_key:
            return
        key = self.selected_key
        try:
            await asyncio.to_thread(self.client.delete_object, self.selected_bucket, key)
        except S3ExplorerError as exc:
            self.notify(str(exc), severity="error")
            return

        self.notify(f"Deleted {self.selected_bucket}/{key}", severity="warning")
        self.selected_key = None
        await self._load_objects(reset=True)
        self.query_one("#details-view", Static).update("Select an object to view metadata and preview.")

    def _update_pagination_status(self) -> None:
        status = self.query_one("#pagination-status", Static)
        if self.next_token:
            status.update("Load more: available (press l)")
            return
        status.update("Load more: end of list")
