# Security scan of provided files

Date: 2026-12-05. Files were extracted into an isolated scratch folder and inspected before being copied here.

| Check | Result |
| --- | --- |
| Zip entries: path traversal, symlinks, executables | none |
| Compression ratio (zip bomb) | normal, about 3 to 1 |
| `check_format.py` (both) | read in full; imports only csv, re, sys, json; read only file access; no network, subprocess, eval or exec |
| CSV and JSON: control bytes, non ASCII bytes | none |
| CSV formula injection (cells starting with = + @) | none |
| URLs, script or shell text, embedded AI instructions | none |
| CSV column counts | consistent (7 per register row, 2 in the key) |
| PDF: JavaScript, OpenAction, Launch, EmbeddedFile, forms, URIs | none |

Verdict: safe to use. SHA256 checksums are in `SOURCE_CHECKSUMS.txt`.
