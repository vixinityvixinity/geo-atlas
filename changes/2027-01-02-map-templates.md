## Map templates and geography pieces in the drawing tool

- **Map**: world, six continents, Southeast Asia and Thailand's provinces, in Equal Earth (default), Mercator or plate
  carrée. The Fill tool colours a country, and the colour stays with the map through resizing and a change of
  projection; there is no automatic legend (older drawings keep theirs). Closed lines drawn inside a country are filled as drawn. Outlines are Natural
  Earth's (public domain, de facto borders, said so on the map), loaded only when a map is used. A scale bar is offered
  on the Southeast Asia and Thailand maps only.
- **Shapes**: a flow arrow whose width can be set.
- Several maps can share a drawing; the page grows to hold them, and each has its own title and colours. The Delete key removes
  the active one; Undo brings it back.
- **Fill** closes small gaps in an outline, lies under the lines, and colours a country up to its border.
- Rebuild the outlines with `08_Tools/diagrams/map_templates.py`.
