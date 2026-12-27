## Remove duplicate diagrams

The grayscale soil salinization diagram (VIS-A043) repeated the colour one (VIS-A042) and is now retired: not shown, with its ID and file kept. All 72 diagrams were compared; no other pair was the same figure. At the owner's choice, the lettered stratovolcano (VIS-A049) and the plain ice-albedo loop (VIS-P003) are retired too; the parasitic cone and albedo links moved to the drawings that stay. `08_Tools/diagrams/duplicates.py` (also run by `links.py validate` and CI) fails when a new look-alike is added without a `retired` or `distinct_from` mark.
