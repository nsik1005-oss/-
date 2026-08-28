import { parse } from 'yaml';
import { readFile, writeFile, mkdir, access } from 'node:fs/promises';
import path from 'node:path';
import dotenv from 'dotenv';
import sharp from 'sharp';
import { artPrompt } from './style.ts';
import { providerFromEnv } from './providers.ts';
import { CARD, type Episode } from '../cards/compose.ts';

dotenv.config();

/**
 * Generates the art for an episode. This is the only step that costs money, so
 * existing cuts are never redrawn on their own — a card is regenerated only when
 * its number is named.
 */

interface Options {
  episodeId: string;
  /** Print the prompts and stop. Costs nothing and catches a bad style suffix. */
  dryRun: boolean;
  /** Card numbers to redraw even though a file already exists. */
  regenerate: Set<number>;
}

async function exists(file: string): Promise<boolean> {
  try {
    await access(file);
    return true;
  } catch {
    return false;
  }
}

export async function generateArt(options: Options): Promise<void> {
  const episode = parse(
    await readFile(path.resolve('episodes', `${options.episodeId}.yaml`), 'utf8'),
  ) as Episode;

  const artDir = path.resolve('out', options.episodeId, 'art');
  await mkdir(artDir, { recursive: true });

  if (options.dryRun) {
    for (const [index, card] of episode.cards.entries()) {
      console.log(`\n--- ${String(index + 1).padStart(2, '0')} ---`);
      console.log(artPrompt(card.art));
    }
    console.log(`\n${episode.cards.length} prompts. Nothing was generated (--dry-run).`);
    return;
  }

  const provider = providerFromEnv();
  console.log(`provider: ${provider.name}`);

  let drawn = 0;
  for (const [index, card] of episode.cards.entries()) {
    const number = index + 1;
    const n = String(number).padStart(2, '0');
    const file = path.join(artDir, `${n}.png`);

    if ((await exists(file)) && !options.regenerate.has(number)) {
      console.log(`${n}  reusing existing cut`);
      continue;
    }

    console.log(`${n}  drawing…`);
    const raw = await provider.generate(artPrompt(card.art));

    // Whatever the provider returned, the composer expects one card-shaped image.
    await sharp(raw)
      .resize(CARD.width, CARD.height, { fit: 'cover', position: 'top' })
      .png()
      .toFile(file);

    drawn++;
  }

  console.log(`\n${drawn} cut(s) drawn, ${episode.cards.length - drawn} reused.`);
  console.log(`Next: npm run compose ${options.episodeId}`);
}

const args = process.argv.slice(2);
const episodeId = args.find((a) => !a.startsWith('--'));
if (!episodeId) {
  console.error('usage: art <episode-id> [--dry-run] [--regenerate 3,7]');
  process.exit(1);
}

const regenerateFlag = args[args.indexOf('--regenerate') + 1];
await generateArt({
  episodeId,
  dryRun: args.includes('--dry-run'),
  regenerate: new Set(
    args.includes('--regenerate') && regenerateFlag
      ? regenerateFlag.split(',').map((s) => Number(s.trim()))
      : [],
  ),
});
