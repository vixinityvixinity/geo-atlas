## Release loads each diagram on its own
- Release build (`08_Tools/build_site.py`): the single 12.0 MB `diagrams-*.js` (9.1 MB gzipped, all 72 diagrams with base64 images) is replaced by one small `diagram-*.js` per diagram (2-3 KB each, 119 KB in all) plus the figure images as real static files `diagram-<sha>.png|jpg|svg`, bytes unchanged. The page carries a ~12 KB index (diagram to concepts) in `data-index`.
- Shell (`atlas-app.js`): opening a concept fetches only the diagram files that list it; thumbnails and figures share the one image URL. Preview builds still embed everything inline.
- Measured: opening Igneous rock downloads 6 KB of scripts + 197 KB of images (was 12.0 MB).
