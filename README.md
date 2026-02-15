# s3-explorer-tui

Terminal UI explorer for MinIO-compatible S3 using Python `textual`.

## Status
Initial implementation in progress. Current build includes:
- Profile loading from TOML config
- Bucket and object listing
- Object metadata + text preview panel
- Basic keyboard navigation and screen flow

## Run
```bash
python main.py
```

## Config
Create `~/.config/s3-explorer-tui/config.toml`:

```toml
[settings]
active_profile = "local-minio"

[profiles.local-minio]
url = "http://localhost:9000"
region = "us-east-1"
access_key = "minioadmin"
secret_key = "minioadmin"
verify_tls = false
addressing_style = "path"
```

`verify_tls = false` is insecure and intended only for local/self-signed environments.
