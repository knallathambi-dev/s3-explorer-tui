# Build Plan: MinIO S3 Explorer TUI (Python `textual`)

## Summary
Build a keyboard-first terminal TUI for MinIO-compatible S3 with `textual`, inspired by `posting` interaction style (shortcuts + command bar).
V1 scope includes: browse buckets, list objects with lazy pagination, prefix filtering, metadata + text preview, and object actions (download, upload, delete).
Configuration is profile-based TOML in XDG config, with required fields: `url`, `region`, `access_key`, `secret_key`.

## Locked Product Decisions
1. Layout: `2-pane split`.
2. Detail behavior: metadata plus text preview for selected object.
3. Core actions in v1: download + upload + delete (with soft confirm).
4. Search/filter: prefix filter only.
5. Large buckets: paged fetch + lazy load via continuation token.
6. Credentials: stored profiles in config file.
7. Config format/location: `~/.config/s3-explorer-tui/config.toml`.
8. S3 addressing: path-style default.
9. Auth fields in v1: no session token.
10. TLS verify default: OFF by default (with clear insecure status indicator in UI).
11. Retry behavior: no automatic retries.
12. Done criteria: interactive app + tests + docs.

## Architecture and Implementation Spec
1. Runtime and deps:
- Python `>=3.11`.
- Add deps: `textual`, `boto3`, `botocore`, `pytest`, `pytest-asyncio`, `moto` or `botocore.stub`.
- Keep S3 client calls via boto3; run blocking calls in worker thread (`asyncio.to_thread`) to keep TUI responsive.

2. Module structure:
- `s3_explorer_tui/app.py`: Textual `App` bootstrap, routing, keymap registration.
- `s3_explorer_tui/config.py`: profile schema, load/save TOML, validation.
- `s3_explorer_tui/s3_client.py`: MinIO S3 adapter (list buckets, list objects paged, head/get/put/delete, download/upload).
- `s3_explorer_tui/models.py`: typed dataclasses (`Profile`, `BucketItem`, `ObjectItem`, `ObjectDetails`).
- `s3_explorer_tui/ui/screens/profile_screen.py`: select/create/edit profile.
- `s3_explorer_tui/ui/screens/explorer_screen.py`: 2-pane explorer + preview/details panel.
- `s3_explorer_tui/ui/widgets/command_bar.py`: posting-style command launcher.
- `s3_explorer_tui/ui/dialogs/*.py`: path prompt, upload source prompt, delete confirm.
- `main.py`: entrypoint to run app.

3. Public interfaces/types:
- Config schema (`config.toml`):
```toml
[settings]
active_profile = "local-minio"

[profiles.local-minio]
url = "https://minio.example.local"
region = "us-east-1"
access_key = "..."
secret_key = "..."
verify_tls = false
addressing_style = "path"
```
- `S3ClientAdapter` methods:
  - `list_buckets() -> list[BucketItem]`
  - `list_objects(bucket: str, prefix: str, continuation: str | None) -> tuple[list[ObjectItem], str | None]`
  - `head_object(bucket: str, key: str) -> ObjectDetails`
  - `get_text_preview(bucket: str, key: str, max_bytes: int) -> str | bytes`
  - `download_object(bucket: str, key: str, dest_path: str) -> None`
  - `upload_file(bucket: str, key: str, source_path: str) -> None`
  - `delete_object(bucket: str, key: str) -> None`

4. UI/UX behavior:
- Screen 1: profile picker/editor.
- Screen 2: explorer.
- Left pane: bucket list.
- Right pane: object list with prefix input at top and lazy “load more” behavior.
- Details/preview area in right pane lower section for selected object.
- Command bar (e.g. `:`) with actions:
  - `profile.switch`
  - `bucket.refresh`
  - `object.download`
  - `object.upload`
  - `object.delete`
  - `filter.set_prefix`
- Keybindings (initial):
  - `j/k` or arrows: move selection
  - `enter`: open bucket or object details
  - `d`: download
  - `u`: upload
  - `x`: delete (soft confirm)
  - `/`: focus prefix filter
  - `:`: command bar
  - `r`: refresh
- Delete confirm: single prompt showing full `bucket/key`; optional session toggle to skip further confirms this session only.
- TLS warning badge always visible when `verify_tls=false`.

5. S3/MinIO behavior:
- Create boto3 client with explicit `endpoint_url`, `region_name`, access key/secret, `verify`, and `Config(s3={"addressing_style":"path"}, retries={"max_attempts":1,"mode":"standard"})`.
- Listing uses `list_objects_v2` with `Prefix`, `ContinuationToken`, `MaxKeys`.
- Text preview reads first N bytes (default 64 KiB), attempts UTF-8 decode with replacement; binary/non-text shows “binary preview unavailable”.
- No auto retries; all errors surfaced with clear action-specific message.

6. Error handling:
- Normalize common failures: auth failure, endpoint unreachable, bucket missing, permission denied, upload path missing, delete forbidden.
- Non-blocking notifications in footer/status bar.
- Keep current view state on recoverable failures.

## Test Cases and Scenarios
1. Config tests:
- Create/load config with multiple profiles.
- Validation fails if any required field missing.
- Default path resolution to XDG config.

2. S3 adapter unit/integration-mock tests:
- Bucket listing success/failure.
- Object listing pagination with continuation.
- Prefix filtering passes correct API params.
- Download/upload/delete call correct client APIs.
- Preview path for text and binary-like payload.

3. TUI behavior tests:
- Profile selection transitions to explorer.
- Filter input updates list query.
- Load-more fetch appends object rows.
- Command bar triggers mapped action.
- Delete action shows soft confirm and respects session bypass toggle.
- TLS insecure badge visible when verify is off.

4. Acceptance scenarios (manual + automated smoke):
- Connect to MinIO profile and list buckets.
- Navigate to bucket, filter by prefix, paginate results.
- View metadata + text preview for object.
- Download object to prompted path.
- Upload local file to chosen bucket/key.
- Delete object with confirmation.
- README walkthrough completes successfully on a fresh machine.

## Documentation Deliverables
1. `README.md`:
- Install/run instructions.
- Config file location and schema.
- Keybindings and command bar commands.
- MinIO-specific notes (endpoint URL, path-style, TLS verify warning).
2. Troubleshooting section:
- Invalid certs, auth errors, permission failures, network unreachable.

## Assumptions and Defaults
1. OS target is local developer environments with XDG-compatible config path.
2. Only MinIO-compatible S3 is targeted in v1 (not AWS-specific auth flows).
3. Text preview size default is `64 KiB`.
4. Upload target key defaults to current prefix + filename unless user edits.
5. No background transfer queue in v1; actions are foreground with progress indicator.
6. No object versioning UI in v1.
7. No retries means single attempt per operation, with explicit user re-run.
