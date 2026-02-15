# Implementation Tasks: MinIO S3 Explorer TUI

## Phase 0: Project Setup
- [ ] Update `pyproject.toml` to require Python `>=3.11`.
- [ ] Add runtime dependencies: `textual`, `boto3`, `botocore`.
- [ ] Add test dependencies: `pytest`, `pytest-asyncio`, and either `moto` or `botocore.stub` strategy.
- [ ] Create package structure: `s3_explorer_tui/` with `__init__.py`.
- [ ] Replace placeholder `main.py` with app entrypoint wiring.

## Phase 1: Domain Models and Config Layer
- [ ] Implement `s3_explorer_tui/models.py` dataclasses:
  - [ ] `Profile`
  - [ ] `BucketItem`
  - [ ] `ObjectItem`
  - [ ] `ObjectDetails`
- [ ] Implement `s3_explorer_tui/config.py`:
  - [ ] Resolve config path to `~/.config/s3-explorer-tui/config.toml`.
  - [ ] Load TOML using `tomllib`.
  - [ ] Validate required profile fields: `url`, `region`, `access_key`, `secret_key`.
  - [ ] Support optional fields: `verify_tls`, `addressing_style`.
  - [ ] Persist updated config/profile data safely.
  - [ ] Expose helper to get/set active profile.

## Phase 2: S3 Adapter for MinIO
- [ ] Implement `s3_explorer_tui/s3_client.py` with `S3ClientAdapter`.
- [ ] Build boto3 client with:
  - [ ] `endpoint_url`, `region_name`, access key/secret.
  - [ ] `verify` from profile.
  - [ ] `addressing_style=path` default.
  - [ ] retries disabled effectively (`max_attempts=1`).
- [ ] Implement adapter methods:
  - [ ] `list_buckets()`
  - [ ] `list_objects(bucket, prefix, continuation)` with continuation token return.
  - [ ] `head_object(bucket, key)`
  - [ ] `get_text_preview(bucket, key, max_bytes=65536)`
  - [ ] `download_object(bucket, key, dest_path)`
  - [ ] `upload_file(bucket, key, source_path)`
  - [ ] `delete_object(bucket, key)`
- [ ] Normalize common errors to user-friendly app exceptions/messages.

## Phase 3: Textual App Skeleton and Navigation
- [ ] Implement `s3_explorer_tui/app.py` Textual app bootstrap.
- [ ] Add screen routing:
  - [ ] Profile screen first.
  - [ ] Explorer screen after profile selection.
- [ ] Implement keyboard binding registry in app-level config.
- [ ] Ensure blocking S3 operations run in worker threads (`asyncio.to_thread`).

## Phase 4: Profile Management UI
- [ ] Create `s3_explorer_tui/ui/screens/profile_screen.py`.
- [ ] Add profile list/select flow.
- [ ] Add profile create/edit form fields:
  - [ ] URL
  - [ ] Region
  - [ ] Access key
  - [ ] Secret key
  - [ ] Verify TLS toggle (default OFF)
  - [ ] Addressing style (default path)
- [ ] Save profile changes to TOML.
- [ ] Show validation errors inline.

## Phase 5: Explorer UI (2-Pane)
- [ ] Create `s3_explorer_tui/ui/screens/explorer_screen.py`.
- [ ] Left pane: bucket list widget + refresh behavior.
- [ ] Right pane:
  - [ ] Prefix input field.
  - [ ] Object list table/list view.
  - [ ] Metadata + preview panel for selected object.
- [ ] Implement bucket selection -> object list fetch.
- [ ] Implement lazy pagination (“load more” trigger/action).
- [ ] Keep view state stable on recoverable failures.

## Phase 6: Command Bar and Keybindings
- [ ] Create `s3_explorer_tui/ui/widgets/command_bar.py`.
- [ ] Implement command palette style invocation (`:`).
- [ ] Register commands:
  - [ ] `profile.switch`
  - [ ] `bucket.refresh`
  - [ ] `object.download`
  - [ ] `object.upload`
  - [ ] `object.delete`
  - [ ] `filter.set_prefix`
- [ ] Implement keybindings:
  - [ ] `j/k` + arrows for selection
  - [ ] `enter`
  - [ ] `d` download
  - [ ] `u` upload
  - [ ] `x` delete
  - [ ] `/` prefix filter focus
  - [ ] `:` command bar
  - [ ] `r` refresh

## Phase 7: Object Actions and Dialogs
- [ ] Create dialogs in `s3_explorer_tui/ui/dialogs/`:
  - [ ] Download destination prompt (per-action path prompt)
  - [ ] Upload source file + target key prompt
  - [ ] Soft delete confirmation
- [ ] Download flow:
  - [ ] Prompt destination path.
  - [ ] Execute download and notify result.
- [ ] Upload flow:
  - [ ] Prompt local source path.
  - [ ] Pre-fill target key from current prefix + filename.
  - [ ] Execute upload and refresh object list.
- [ ] Delete flow:
  - [ ] Show bucket/key in confirm prompt.
  - [ ] Support session-only “skip next confirms” toggle.
  - [ ] Execute delete and refresh object list.

## Phase 8: Preview, Metadata, and Safety Signals
- [ ] Metadata panel shows: size, type/content-type, ETag, last-modified, storage class, custom metadata.
- [ ] Preview panel fetches first 64 KiB.
- [ ] Decode UTF-8 with replacement; show binary fallback message when non-text.
- [ ] Display persistent insecure-mode indicator when `verify_tls=false`.

## Phase 9: Error Handling and Notifications
- [ ] Add centralized mapping for common errors:
  - [ ] Authentication failure
  - [ ] Endpoint/network unreachable
  - [ ] Access denied
  - [ ] Missing bucket/object
  - [ ] Invalid local upload/download path
- [ ] Surface errors in non-blocking status/footer notifications.
- [ ] Add action-context messages (which bucket/key/action failed).

## Phase 10: Testing
- [ ] Add config tests:
  - [ ] path resolution
  - [ ] parse/write roundtrip
  - [ ] validation failures
- [ ] Add S3 adapter tests with mocks/stubs:
  - [ ] pagination + prefix
  - [ ] head + preview
  - [ ] download/upload/delete call behavior
  - [ ] error mapping
- [ ] Add TUI behavior tests:
  - [ ] profile -> explorer transition
  - [ ] prefix filter interactions
  - [ ] lazy load append behavior
  - [ ] command bar action dispatch
  - [ ] delete confirmation flow
  - [ ] insecure TLS indicator visibility

## Phase 11: Documentation and Acceptance
- [ ] Update `README.md` with:
  - [ ] install instructions
  - [ ] run command
  - [ ] config schema and location
  - [ ] keybindings and commands
  - [ ] MinIO-specific notes (path style, TLS warning)
  - [ ] troubleshooting section
- [ ] Run acceptance checklist manually against MinIO:
  - [ ] connect and list buckets
  - [ ] browse with prefix filter
  - [ ] paginate
  - [ ] metadata + preview
  - [ ] download
  - [ ] upload
  - [ ] delete

## Suggested Execution Order (Milestones)
1. Foundation: Phase 0-2
2. Usable UI: Phase 3-5
3. Power UX: Phase 6-8
4. Hardening: Phase 9-10
5. Ship prep: Phase 11
