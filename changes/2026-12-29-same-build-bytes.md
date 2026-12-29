## Same build bytes on Windows and Linux (2026-12-29)

- `build_site.py` pins the gzip operating-system byte, so a Windows rebuild matches the Actions handoff. Linux output with Python 3.12 is unchanged.
- The release checklist opens with the current publish rules.
