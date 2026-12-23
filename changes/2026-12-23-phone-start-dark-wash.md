## Phone start view, device dark mode and background wash

- Phone: map names are smaller (branch 16 to 13.5px, subject 12.5 to 11px, concept names 8% smaller) and the title and Search are reduced, matching the 85% Safari page zoom the owner chose. The start view still fits the whole atlas; Search keeps a 44px touch area.
- The atlas follows the device's light or dark setting, live, using its own dark palette. The Dark mode switch overrides it; only a choice that differs from the device is stored (`geography-atlas-appearance`, replacing `geography-atlas-theme`). `color-scheme` and `darkreader-lock` metadata tell browsers and extensions not to recolour the page.
- A static, low-contrast gradient wash sits behind the transparent map in both themes. It is CSS only and is not redrawn when the map moves.
- `check-theme.cjs` covers theme behaviour and the phone fit at three iPhone Safari sizes (CI).
