import sharp from 'sharp';
import { parse } from 'yaml';
import { readFile, mkdir, access } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

/**
 * Composes an episode's cards. The image model never draws text — Korean comes
 * out as garbage — so art and type are separate layers and this is the one that
 * puts words on the page. Re-running it is free, which is what makes fixing a
 * sentence after seeing it cost nothing.
 */

export const CARD = { width: 1080, height: 1350 } as const;

const INK = '#1A1A1A';
const PAPER = '#F7F3EC';
const ACCENT = '#E9A93C';
const HANDLE = '@dadeul.cheoeum';

const MARGIN = 84;
const TEXT_WIDTH = CARD.width - MARGIN * 2;
/** The band the art must leave empty — the style suffix asks for exactly this. */
const BAND = 430;
const FADE = 120;

export interface Card {
  art?: string;
  /** Card news only: the small accent line above the body. */
  label?: string;
  text: string;
}

export interface Episode {
  id: string;
  title: string;
  kind?: 'cardnews' | 'illustrated';
  cards: Card[];
}

/**
 * Hangul advances a full em in Pretendard, Latin roughly half. Estimating rather
 * than measuring is accurate enough to wrap a two-line caption and keeps the
 * composer free of a headless text-shaping dependency.
 */
function charWidth(ch: string, size: number): number {
  const code = ch.codePointAt(0) ?? 0;
  const wide =
    (code >= 0x1100 && code <= 0x11ff) ||
    (code >= 0x3000 && code <= 0x303f) ||
    (code >= 0xac00 && code <= 0xd7a3) ||
    (code >= 0x4e00 && code <= 0x9fff) ||
    (code >= 0xff00 && code <= 0xff60);
  return size * (wide ? 1.0 : 0.52);
}

function wrap(text: string, size: number, maxWidth: number): string[] {
  const lines: string[] = [];

  for (const paragraph of text.split('\n')) {
    let line = '';
    let width = 0;
    const flush = () => {
      if (line.trim()) lines.push(line.trimEnd());
      line = '';
      width = 0;
    };

    for (const token of paragraph.split(/(\s+)/)) {
      if (!token) continue;
      const tokenWidth = [...token].reduce((sum, c) => sum + charWidth(c, size), 0);

      if (width + tokenWidth > maxWidth && line.trim()) {
        flush();
        if (/^\s+$/.test(token)) continue;
      }

      if (tokenWidth > maxWidth) {
        for (const ch of token) {
          const w = charWidth(ch, size);
          if (width + w > maxWidth) flush();
          line += ch;
          width += w;
        }
      } else {
        line += token;
        width += tokenWidth;
      }
    }
    flush();
  }

  return lines;
}

/** Shrinks until the text fits the band. A long sentence never overflows. */
function fit(text: string, base: number, maxLines: number): { size: number; lines: string[] } {
  for (let size = base; size > base * 0.62; size -= 2) {
    const lines = wrap(text, size, TEXT_WIDTH);
    if (lines.length <= maxLines) return { size, lines };
  }
  const size = Math.round(base * 0.62);
  return { size, lines: wrap(text, size, TEXT_WIDTH) };
}

const esc = (s: string): string =>
  s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

type Role = 'hook' | 'body' | 'cta';

function roleOf(index: number, total: number): Role {
  if (index === 0) return 'hook';
  if (index === total - 1) return 'cta';
  return 'body';
}

/**
 * Card news is type the whole way down: no art to leave room for, so the body
 * starts near the top and runs long. The accent label is what gives a feed of
 * nine thumbnails its rhythm — it reads as a chapter number at a glance.
 */
function cardNews(card: Card, role: Role): Buffer {
  const onAccent = role === 'cta';
  const ground = onAccent ? ACCENT : PAPER;
  const quiet = onAccent ? INK : ACCENT;

  const base = role === 'hook' ? 70 : 52;
  const { size, lines } = fit(card.text, base, 9);
  const lineHeight = Math.round(size * 1.55);

  const hasLabel = Boolean(card.label && role !== 'hook');
  const top = hasLabel ? 420 : role === 'hook' ? 520 : 360;

  const label = hasLabel
    ? `<text x="${MARGIN}" y="${top - 86}" font-family="Pretendard" font-size="34" ` +
      `font-weight="700" fill="${quiet}" letter-spacing="0.5">${esc(card.label!)}</text>`
    : '';

  const rule =
    role === 'hook'
      ? `<rect x="${MARGIN}" y="${top - 92}" width="112" height="9" fill="${ACCENT}"/>`
      : '';

  const body = lines
    .map(
      (line, i) =>
        `<text x="${MARGIN}" y="${top + i * lineHeight}" font-family="Pretendard" ` +
        `font-size="${size}" font-weight="${role === 'hook' ? 700 : 500}" fill="${INK}" ` +
        `letter-spacing="-0.5">${esc(line)}</text>`,
    )
    .join('');

  return Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${CARD.width}" height="${CARD.height}">
  <rect width="${CARD.width}" height="${CARD.height}" fill="${ground}"/>
  ${rule}${label}${body}
  <text x="${MARGIN}" y="${CARD.height - 72}" font-family="Pretendard" font-size="24"
        font-weight="600" fill="${quiet}" letter-spacing="0.5">${HANDLE}</text>
</svg>`);
}

/**
 * The type layer. Every card puts its text in the same place — that repetition
 * is what makes a feed of nine thumbnails read as one account.
 */
function typeLayer(text: string, role: Role): Buffer {
  const onAccent = role === 'cta';
  const bandFill = onAccent ? ACCENT : PAPER;
  const ink = INK;

  const { size, lines } = role === 'hook' ? fit(text, 66, 3) : fit(text, 46, 4);
  const lineHeight = Math.round(size * 1.5);

  const lastBaseline = CARD.height - 136;
  const firstBaseline = lastBaseline - (lines.length - 1) * lineHeight;

  const accentBar =
    role === 'hook'
      ? `<rect x="${MARGIN}" y="${firstBaseline - size - 44}" width="112" height="9" fill="${ACCENT}"/>`
      : '';

  const body = lines
    .map(
      (line, i) =>
        `<text x="${MARGIN}" y="${firstBaseline + i * lineHeight}" font-family="Pretendard" ` +
        `font-size="${size}" font-weight="${role === 'hook' ? 700 : 600}" fill="${ink}" ` +
        `letter-spacing="-0.5">${esc(line)}</text>`,
    )
    .join('');

  return Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${CARD.width}" height="${CARD.height}">
  <defs>
    <linearGradient id="fade" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="${bandFill}" stop-opacity="0"/>
      <stop offset="100%" stop-color="${bandFill}" stop-opacity="1"/>
    </linearGradient>
  </defs>
  <rect x="0" y="${CARD.height - BAND - FADE}" width="${CARD.width}" height="${FADE}" fill="url(#fade)"/>
  <rect x="0" y="${CARD.height - BAND}" width="${CARD.width}" height="${BAND}" fill="${bandFill}"/>
  ${accentBar}
  ${body}
  <text x="${MARGIN}" y="${CARD.height - 56}" font-family="Pretendard" font-size="24"
        font-weight="600" fill="${onAccent ? INK : ACCENT}" letter-spacing="0.5">${HANDLE}</text>
</svg>`);
}

/**
 * Stands in until the art exists. It prints the prompt it is holding a place
 * for, so a composed sheet can be reviewed for wording and layout before a
 * single image has been paid for.
 */
function placeholderArt(prompt: string, index: number): Buffer {
  const lines = wrap(prompt, 26, TEXT_WIDTH - 40).slice(0, 6);
  const text = lines
    .map(
      (line, i) =>
        `<text x="${MARGIN + 20}" y="${210 + i * 40}" font-family="Pretendard" font-size="26" ` +
        `fill="#8A8378">${esc(line)}</text>`,
    )
    .join('');

  return Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${CARD.width}" height="${CARD.height}">
  <rect width="${CARD.width}" height="${CARD.height}" fill="${PAPER}"/>
  <rect x="${MARGIN}" y="120" width="${TEXT_WIDTH}" height="${CARD.height - BAND - 200}"
        fill="none" stroke="#D6CFC2" stroke-width="4" stroke-dasharray="14 12" rx="18"/>
  <circle cx="${CARD.width - MARGIN - 46}" cy="176" r="30" fill="${ACCENT}"/>
  <text x="${MARGIN + 20}" y="172" font-family="Pretendard" font-size="30" font-weight="700"
        fill="${INK}">ART ${String(index + 1).padStart(2, '0')}</text>
  ${text}
</svg>`);
}

async function exists(file: string): Promise<boolean> {
  try {
    await access(file);
    return true;
  } catch {
    return false;
  }
}

export async function composeEpisode(episodeId: string): Promise<string[]> {
  const episode = parse(
    await readFile(path.resolve('episodes', `${episodeId}.yaml`), 'utf8'),
  ) as Episode;

  const outDir = path.resolve('out', episodeId, 'cards');
  await mkdir(outDir, { recursive: true });

  const written: string[] = [];

  for (const [index, card] of episode.cards.entries()) {
    const n = String(index + 1).padStart(2, '0');
    const artFile = path.resolve('out', episodeId, 'art', `${n}.png`);

    const role = roleOf(index, episode.cards.length);

    if (episode.kind === 'cardnews') {
      const out = path.join(outDir, `${n}.jpg`);
      await sharp(cardNews(card, role))
        .jpeg({ quality: 92, chromaSubsampling: '4:4:4' })
        .toFile(out);
      written.push(out);
      continue;
    }

    const base = (await exists(artFile))
      ? sharp(artFile).resize(CARD.width, CARD.height, { fit: 'cover', position: 'top' })
      : sharp(placeholderArt(card.art ?? '', index));

    const out = path.join(outDir, `${n}.jpg`);
    await base
      .composite([{ input: typeLayer(card.text, role) }])
      .jpeg({ quality: 92, chromaSubsampling: '4:4:4' })
      .toFile(out);

    written.push(out);
  }

  return written;
}

/** A single sheet for reviewing all ten at once, the way the feed shows them. */
export async function contactSheet(episodeId: string, cards: string[]): Promise<string> {
  const cols = 5;
  const w = 340;
  const h = Math.round((w * CARD.height) / CARD.width);
  const gap = 16;
  const rows = Math.ceil(cards.length / cols);

  const thumbs = await Promise.all(
    cards.map((file) => sharp(file).resize(w, h).toBuffer()),
  );

  const out = path.resolve('out', episodeId, 'sheet.jpg');
  await sharp({
    create: {
      width: cols * w + gap * (cols + 1),
      height: rows * h + gap * (rows + 1),
      channels: 3,
      background: '#E4DED2',
    },
  })
    .composite(
      thumbs.map((input, i) => ({
        input,
        left: gap + (i % cols) * (w + gap),
        top: gap + Math.floor(i / cols) * (h + gap),
      })),
    )
    .jpeg({ quality: 88 })
    .toFile(out);

  return out;
}

// Guarded so importing CARD or Episode from here does not compose an episode.
if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  const episodeId = process.argv[2];
  if (!episodeId) {
    console.error('usage: compose <episode-id>');
    process.exit(1);
  }

  const cards = await composeEpisode(episodeId);
  const sheet = await contactSheet(episodeId, cards);
  console.log(`${cards.length} cards -> ${path.relative(process.cwd(), path.dirname(cards[0]!))}`);
  console.log(`sheet     -> ${path.relative(process.cwd(), sheet)}`);
}
