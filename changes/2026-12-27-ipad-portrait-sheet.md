## iPad: bottom sheet in portrait, narrow column in landscape

- An iPad held in portrait, at any size, and any window under 780 px use the phone's draggable bottom sheet with the map at full width. Browse lives in the sheet. A new concept replaces the sheet's content at half height, and closing it returns to the previous concept.
- iPad landscape keeps the 244 px column and the PC-style windows. Closing a diagram, or tapping the map, folds it to a visible thumbnail that reopens it.
- Rotation and Split View keep the concept, zoom, open diagram, ink and reading history. The map no longer reserves a strip for the column in sheet mode.
- One media condition now decides the layout in the script and every style block. Mouse-driven windows keep their layout and window behaviour from 780 px up.
- Added `check-ipad.cjs` with touch emulation at 820x1180, 1180x820, 1024x1366, 1032x1376 and a 507 px Split View.
