import type { Concept } from './concept.ts';

/** Instagram truncates captions past 2,200 characters and ignores hashtags past 30. */
const MAX_CAPTION_CHARS = 2200;
const MAX_HASHTAGS = 30;

/**
 * Builds the caption text written beside the finished video. Nothing posts it;
 * the limits are respected so what you paste by hand is what actually survives.
 * Returns an empty string when a concept defines no caption at all.
 */
export function buildCaption(concept: Concept): string {
  const { hook, body, cta } = concept.caption;

  const tags = concept.hashtags
    .map((t) => (t.startsWith('#') ? t : `#${t}`))
    .filter((t, i, arr) => arr.indexOf(t) === i)
    .slice(0, MAX_HASHTAGS);

  const blocks = [hook, body, cta, tags.join(' ')].map((s) => s.trim()).filter(Boolean);
  if (blocks.length === 0) return '';

  const caption = blocks.join('\n\n');
  if (caption.length <= MAX_CAPTION_CHARS) return caption;

  // Trim the body rather than the hashtags: reach depends on the tags surviving.
  const fixed = [hook, cta, tags.join(' ')].filter(Boolean).join('\n\n');
  const room = MAX_CAPTION_CHARS - fixed.length - 4;
  if (room <= 0) return fixed.slice(0, MAX_CAPTION_CHARS);
  return [hook, `${body.slice(0, room).trimEnd()}…`, cta, tags.join(' ')].filter(Boolean).join('\n\n');
}
