## Brightness and contrast sliders in View

A closed drop-down under the Dark mode row in View holds brightness (70–130%) and contrast (80–130%) sliders and a Reset button. It works in light and dark mode, with separate remembered values for each, so tuning one never changes the other. One CSS filter on the root covers the map, windows, diagrams and lab dialog; it exists only while the current mode's value differs from 100%, so the default path is unchanged. Stored on the device (`geography-atlas-display`) and applied before first paint. `check-theme.cjs` covers it.
