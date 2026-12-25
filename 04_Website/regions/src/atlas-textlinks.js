// In-text concept links: a description keeps its sourced wording; links are offsets into it
// (03_Atlas_Core/text_links, built by 08_Tools/descriptions/text_links.py). A tap opens the same peek card as a diagram label.
function linkedText(text, links, parent, cls, here) {
  const p = element('p', '', parent, cls);
  let at = 0;
  for (const [start, end, target] of links) {
    if (start < at || end > text.length || !model.index || !model.index.has(target)) continue;
    if (start > at) p.append(text.slice(at, start));
    const span = element('span', text.slice(start, end), p, 'tl');
    span.tabIndex = 0; span.setAttribute('role', 'button');
    const part = { concept: target, label_en: text.slice(start, end), caption_en: '' };
    const open = e => { e.preventDefault(); e.stopPropagation(); if (peekPart && peekPart.concept === target && peekCard.classList.contains('open')) closePeek(); else peek(part, span, here); };
    span.addEventListener('click', open);
    span.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') open(e); });
    at = end;
  }
  if (at < text.length) p.append(text.slice(at));
  return p;
}
