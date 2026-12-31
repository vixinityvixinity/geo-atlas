## Publish the site on GitHub Pages

- New manual workflow `publish site` (`.github/workflows/publish-site.yml`): builds main with `08_Tools/build_site.py` and deploys it to https://vixinityvixinity.github.io/geo-atlas/. It runs only after verify has passed on the same commit, and never on push or merge.
- Release steps are at the top of `00_Master/RELEASE_CHECKLIST.md`. The ChatGPT Sites copy stays up until the owner retires it.
