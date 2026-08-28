/**
 * The account's drawing style, appended to every art prompt. This string is the
 * definition of what the feed looks like — changing it changes the account, so
 * it changes by season and by intent, never by accident.
 */
export const STYLE_SUFFIX = [
  'thick bold black outlines, flat solid color fill, no gradients, no shading detail',
  'warm off-white background, limited palette with a single mustard yellow accent',
  'simple geometric shapes',
  'calm neutral facial expressions or figures seen from behind',
  'clean empty space in the lower third of the frame',
  '4:5 vertical composition',
  'no text, no letters, no words anywhere in the image',
].join(', ');

export function artPrompt(art: string): string {
  return `${art}. ${STYLE_SUFFIX}`;
}
