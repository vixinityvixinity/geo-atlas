## Link previews stay above floating windows

The preview card for a linked concept could open behind the concept panel: every tap on a floating window raises its z-index by one with no ceiling, and the card was fixed at 60. The card and quick find now sit far above that count. `check-textlinks.cjs` covers it.
