## Brightness and contrast sliders under Dark mode

A closed drop-down under the Dark mode row in View holds brightness (70–130%) and contrast (80–130%) sliders and a Reset button. It shows only while dark mode is on. One CSS filter on the root covers the map, windows, diagrams and lab dialog; it exists only in dark mode while a value differs from 100%, so light mode and the default path are unchanged. The choice is remembered on the device (`geography-atlas-display`) and applied before first paint. `check-theme.cjs` covers it.
