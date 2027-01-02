// Small drawings for the river pilot's landmarks. Plan views are seen from above; the others are cut through.
// Rule kept throughout: on a bend, the dark cut bank is on the outer side and the sand point bar on the inner side.
const RIVER_ART = (() => {
  const land = '<rect width="120" height="84" fill="#cfdcae"/>';
  const sky = '<rect width="120" height="84" fill="#e6f0f1"/>';
  const water = (d, w) => `<path d="${d}" fill="none" stroke="#5a9dc2" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
  const edge = (d, w = 3) => `<path d="${d}" fill="none" stroke="#7a5b3e" stroke-width="${w}" stroke-linecap="round"/>`;
  const fill = (d, c) => `<path d="${d}" fill="${c}"/>`;
  const dots = (list, r, c) => list.map(([x, y]) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${c}"/>`).join('');
  const arrow = (d, head, c = '#26424f') => `<path d="${d}" fill="none" stroke="${c}" stroke-width="2.2" stroke-linecap="round"/><path d="${head}" fill="${c}"/>`;
  const SAND = '#e6c77f', ROCK = '#b89c7d', DEEP = '#3f7fa6';
  // One bend: flow enters low, swings over the top and leaves low. The top is the outside of the bend.
  const bend = 'M-6 70 C22 70 28 28 60 28 C92 28 98 70 126 70';
  const outer = 'M36 27 C43 19 52 17.5 60 17.5 C68 17.5 77 19 84 27';
  const inner = fill('M41 46 C46 39 53 37 60 37 C67 37 74 39 79 46 C72 52 66 55 60 55 C54 55 48 52 41 46Z', SAND);
  return {
    meander: land + water('M-8 54 C8 54 12 24 34 24 C56 24 56 60 80 60 C102 60 104 30 128 30', 14) +
      fill('M22 43 C25 36 29 33 34 33 C39 33 43 36 46 43 C42 47 38 48 34 48 C30 48 26 46 22 43Z', SAND) + fill('M68 41 C71 48 75 51 80 51 C85 51 89 48 92 41 C88 37 84 36 80 36 C76 36 72 38 68 41Z', SAND) +
      edge('M19 20 C23 15.5 28 14.5 34 14.5 C40 14.5 45 16 49 20', 3.5) + edge('M65 64 C69 68.500 74 69.500 80 69.500 C86 69.500 91 68 95 64', 3.5),
    cutbank: land + water(bend, 18) + edge(outer, 5) + arrow('M52 33 C58 29 66 29 72 32', 'M76 35 L68 34 L72 28Z', '#fff'),
    pointbar: land + water(bend, 18) + inner + dots([[54, 45], [61, 43], [68, 46], [58, 50], [65, 50]], 1.4, '#a8864a') + edge(outer, 2),
    cutoff: land + water('M-6 74 L34 72 C46 66 52 56 48 46 C30 36 32 12 60 12 C88 12 90 36 72 46 C68 56 74 66 86 72 L126 74', 11) +
      water('M44 71 L76 71', 7) + arrow('M50 71 L68 71', 'M74 71 L66 67 L66 75Z', '#fff'),
    oxbow: land + water('M-6 70 C30 66 90 74 126 68', 14) + water('M44 47 C28 38 32 13 60 13 C88 13 92 38 76 47', 10) +
      dots([[46, 52], [50, 55], [74, 52], [70, 55]], 1.6, '#8aa065'),
    floodplain: sky + fill('M0 26 L22 54 L50 58 L50 84 L0 84Z', ROCK) + fill('M120 26 L98 54 L72 58 L72 84 L120 84Z', ROCK) +
      fill('M18 56 L50 58 Q52 70 61 70 Q70 70 72 58 L102 56 L102 84 L18 84Z', '#d9c48e') + fill('M50 58 Q52 70 61 70 Q70 70 72 58Z', '#5a9dc2') +
      edge('M18 55 L50 57.5 M72 57.5 L102 55', 3).replace('#7a5b3e', '#7f9a52'),
    flood: sky + fill('M0 30 L20 56 L100 56 L120 30 L120 84 L0 84Z', ROCK) + fill('M13 47 L107 47 L100 56 L72 58 Q70 70 61 70 Q52 70 50 58 L20 56Z', '#5a9dc2') +
      '<path d="M84 47 V34 M84 34 m-9 0 a9 9 0 1 0 18 0 a9 9 0 1 0 -18 0" fill="#6f8f55" stroke="#6b5240" stroke-width="2.5"/>' +
      fill('M26 47 V38 L34 31 L42 38 V47Z', '#a4574a'),
    levee: sky + fill('M0 66 L30 63 Q40 44 48 50 L52 62 Q61 76 70 62 L74 50 Q82 44 92 63 L120 66 L120 84 L0 84Z', '#d9c48e') +
      fill('M48.5 52 L52 62 Q61 76 70 62 L73.5 52Z', '#5a9dc2') + dots([[36, 55], [42, 50], [80, 50], [86, 55]], 1.7, '#a8864a'),
    delta: '<rect width="120" height="84" fill="#5a9dc2"/>' + fill('M0 0 H120 V30 C96 34 82 30 72 32 L108 66 Q84 78 60 76 Q36 78 12 66 L48 32 C36 30 22 34 0 30Z', '#cfdcae') +
      fill('M60 30 L104 65 Q82 76 60 74 Q38 76 16 65Z', SAND) + water('M60 -4 V30', 9) + water('M60 30 C50 46 36 52 24 68', 4.5) + water('M60 30 C60 48 58 60 61 78', 4.5) + water('M60 30 C70 46 84 52 97 68', 4.5),
    fan: fill('M0 0 H120 V84 H0Z', '#e2d6b2') + fill('M0 0 H52 L56 26 L34 38 L0 34Z', ROCK) + fill('M120 0 H68 L64 26 L86 38 L120 34Z', ROCK) +
      fill('M60 24 L104 72 Q82 84 60 82 Q38 84 16 72Z', SAND) + water('M60 -4 L60 26', 7) + water('M60 26 L36 66 M60 26 L62 72 M60 26 L86 62', 2.4) +
      dots([[60, 40], [50, 52], [72, 54], [44, 68], [78, 68], [62, 62]], 1.5, '#a8864a'),
    braided: land + fill('M-4 20 H124 V66 H-4Z', SAND) +
      water('M-4 40 C20 20 36 28 54 40 S96 62 124 44', 6) + water('M-4 40 C18 62 40 60 54 40 S90 20 124 44', 6) + water('M18 52 C40 46 74 30 100 34', 3.5) +
      dots([[12, 28], [40, 24], [86, 60], [108, 58], [30, 44], [76, 42]], 1.6, '#a8864a'),
    island: land + water('M-6 42 C12 42 22 42 30 42 C44 14 76 14 90 42 C98 42 108 42 126 42', 11) + water('M30 42 C44 70 76 70 90 42', 11) +
      dots([[52, 40], [62, 36], [68, 45], [57, 47]], 5, '#6f8f55'),
    river: land + fill('M0 0 H40 L26 22 L18 12 L0 30Z', ROCK) + fill('M82 84 H120 V40 C108 52 92 66 82 84Z', '#5a9dc2') +
      water('M22 12 C30 30 48 22 50 38 C52 54 74 44 76 58 C78 70 90 66 102 68', 6) + water('M62 6 C60 20 48 24 50 38', 3),
    waterfall: sky + fill('M0 24 H56 L56 66 Q68 80 86 66 L120 66 V84 H0Z', ROCK) + fill('M0 24 H56 V31 H0Z', '#8a6e54') +
      water('M-4 22 H52 Q62 22 63 36 L66 66', 7) + fill('M56 64 H120 V70 H86 Q70 82 56 70Z', '#5a9dc2') + dots([[58, 60], [74, 61], [66, 58]], 2.4, '#fff'),
    plungepool: sky + fill('M0 14 H42 V48 Q44 82 70 78 Q88 74 90 52 L120 50 V84 H0Z', ROCK) +
      fill('M42 48 Q44 82 70 78 Q88 74 90 52Z', DEEP) + water('M-4 12 H40 Q54 12 55 30 L58 52', 8) +
      arrow('M62 60 C66 72 54 74 50 66', 'M48 60 L54 67 L46 69Z', '#fff'),
    erosion: sky + fill('M0 30 H52 Q46 40 40 46 Q34 58 44 70 L120 72 V84 H0Z', ROCK) + fill('M0 30 H52 L50 36 H0Z', '#9bb56b') +
      fill('M44 70 Q34 58 40 46 L120 46 V72Z', '#5a9dc2') + fill('M56 58 l9 -4 5 7 -8 5Z', ROCK) + fill('M76 63 l7 -2 3 6 -7 3Z', ROCK) +
      arrow('M108 55 C88 51 64 54 50 56', 'M44 57 L53 51 L54 61Z', '#fff'),
    sediment: sky + fill('M0 22 H120 V84 H0Z', '#8fc0da') + fill('M0 66 C40 62 80 70 120 64 V84 H0Z', '#d2ae68') + fill('M0 74 C40 70 80 78 120 73 V84 H0Z', SAND) +
      dots([[22, 32], [48, 28], [80, 36], [100, 30]], 2, '#a8864a') + dots([[34, 46], [66, 50], [92, 47]], 3, '#a8864a') + dots([[20, 60], [52, 60], [78, 61], [104, 58]], 4, '#a8864a') +
      arrow('M60 30 V40', 'M60 46 L55.5 38 L64.5 38Z'),
    transport: sky + fill('M0 20 H120 V84 H0Z', '#8fc0da') + fill('M0 68 H120 V84 H0Z', ROCK) +
      arrow('M18 30 H48', 'M55 30 L46 25.5 L46 34.5Z') + dots([[70, 36], [86, 30], [102, 40], [78, 46]], 1.5, '#7a5b3e') +
      '<path d="M12 66 Q24 40 36 66 Q46 48 56 66" fill="none" stroke="#26424f" stroke-width="1.2" stroke-dasharray="3 3"/>' + dots([[24, 53], [46, 57]], 3, '#a8864a') + dots([[72, 64], [90, 63], [106, 65]], 5, '#a8864a'),
    discharge: sky + fill('M0 34 L24 34 Q30 78 60 78 Q90 78 96 34 L120 34 V84 H0Z', ROCK) + fill('M26 44 Q33 78 60 78 Q87 78 94 44Z', '#5a9dc2') +
      '<path d="M26 44 Q33 78 60 78 Q87 78 94 44Z" fill="none" stroke="#fff" stroke-width="1.6" stroke-dasharray="4 3"/>' + arrow('M46 56 H70', 'M77 56 L68 51.5 L68 60.5Z', '#fff'),
  };
})();
const riverArt = (key, cls = '') => `<svg class="rv-art ${cls}" viewBox="0 0 120 84" aria-hidden="true" preserveAspectRatio="xMidYMid slice">${RIVER_ART[key]}</svg>`;
