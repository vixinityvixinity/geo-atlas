## Brightness and contrast sliders in View

View now has Display sliders for brightness (70–130%) and contrast (80–130%) with a Reset button. One CSS filter on the root covers the map, windows, diagrams and lab dialog; it exists only while a value differs from 100%, so the default path is unchanged. The choice is remembered on the device (`geography-atlas-display`) and applied before first paint. Ranges keep body text near 4.5:1 contrast at the ends. `check-theme.cjs` covers it.
