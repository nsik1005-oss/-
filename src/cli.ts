#!/usr/bin/env node
import path from 'node:path';
import { make } from './pipeline.ts';
import { listConcepts, totalDuration } from './concept.ts';
import { loadCast, upsertMember, readPhotoDir, imageFormat, type CastMember } from './cast.ts';
import { uploadLocalImage, trainSoulId, listMotions, closeClients } from './higgsfield.ts';
import { assertFfmpegAvailable } from './ffmpeg.ts';
import { configStatus } from './config.ts';
import { checkPublishingQuota } from './instagram.ts';
import { logger } from './logger.ts';

interface Flags {
  _: string[];
  [key: string]: string | boolean | string[];
}

function parseArgs(argv: string[]): Flags {
  const flags: Flags = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i]!;
    if (arg.startsWith('--')) {
      const key = arg.slice(2);
      const next = argv[i + 1];
      if (next === undefined || next.startsWith('--')) flags[key] = true;
      else {
        flags[key] = next;
        i++;
      }
    } else flags._.push(arg);
  }
  return flags;
}

const str = (flags: Flags, key: string): string | undefined =>
  typeof flags[key] === 'string' ? (flags[key] as string) : undefined;
const bool = (flags: Flags, key: string): boolean => flags[key] === true || flags[key] === 'true';

const USAGE = `
hixfield — Higgsfield video generation with a fixed cast, straight through to Instagram Reels

  npm run make -- --concept <id>        generate, assemble and publish a Reel
  npm run make -- --concept <id> --dry-run    everything except publishing
  npm run make -- --concept <id> --plan-only  validate the concept and cast only

  npm run cast -- add <key> --name "<name>" --photos <dir> [--appearance "..."]
  npm run cast -- add <key> --name "<name>" --photo <file> --quick
  npm run cast -- list

  hixfield concepts                     list available concepts
  hixfield motions                      list Higgsfield motion presets
  hixfield doctor                       check credentials and local tooling

make flags:
  --concept <id>      concept id or path to a .yaml file   (required)
  --dry-run           stop after the local cut is rendered
  --plan-only         validate only; generates nothing
  --fresh             ignore checkpoints and regenerate every shot
  --run-id <id>       resume or publish a specific previous run
  --no-share-to-feed  publish to Reels only, not the profile grid
`;

async function main(): Promise<void> {
  const argv = process.argv.slice(2);
  const command = argv[0];
  const flags = parseArgs(argv.slice(1));

  switch (command) {
    case 'make':
      return cmdMake(flags);
    case 'cast':
      return cmdCast(flags);
    case 'concepts':
      return cmdConcepts();
    case 'motions':
      return cmdMotions();
    case 'doctor':
      return cmdDoctor();
    case undefined:
    case 'help':
    case '--help':
    case '-h':
      console.log(USAGE);
      return;
    default:
      console.error(`Unknown command: ${command}`);
      console.log(USAGE);
      process.exitCode = 1;
  }
}

async function cmdMake(flags: Flags): Promise<void> {
  const concept = str(flags, 'concept') ?? flags._[0];
  if (!concept) throw new Error('--concept is required. Run `hixfield concepts` to see the options.');

  await make({
    concept,
    dryRun: bool(flags, 'dry-run'),
    planOnly: bool(flags, 'plan-only'),
    fresh: bool(flags, 'fresh'),
    runId: str(flags, 'run-id'),
    // Default on: a Reel that also lands on the grid gets meaningfully more reach.
    shareToFeed: !bool(flags, 'no-share-to-feed'),
  });
}

async function cmdCast(flags: Flags): Promise<void> {
  const sub = flags._[0];

  if (sub === 'list') {
    const members = await loadCast();
    if (members.length === 0) {
      logger.info('No cast registered yet. Add one with `npm run cast -- add <key> --name "..." --photos <dir>`.');
      return;
    }
    for (const m of members) {
      const lock = m.soulId ? `Soul ID ${m.soulId}` : 'single reference image (weaker)';
      logger.info(`${m.key}  —  ${m.name}  [${lock}]`);
      if (m.appearance) logger.detail(`    ${m.appearance}`);
    }
    return;
  }

  if (sub !== 'add') throw new Error('Usage: hixfield cast add <key> --name "<name>" --photos <dir>');

  const key = flags._[1];
  const name = str(flags, 'name');
  const photos = str(flags, 'photos');
  const photo = str(flags, 'photo');
  const appearance = str(flags, 'appearance') ?? '';
  const quick = bool(flags, 'quick');

  if (!key) throw new Error('A cast key is required, e.g. `hixfield cast add ara --name "Ara" --photos ./photos/ara`');
  if (!name) throw new Error('--name is required.');
  if (!photos && !photo) throw new Error('Provide --photos <dir> to train a Soul ID, or --photo <file> --quick.');

  try {
    if (quick || (photo && !photos)) {
      // Quick path: one reference still, usable immediately, drifts more.
      const files = await readPhotoDir(path.dirname(path.resolve(photo!)));
      const chosen = files.find((f) => f.file === path.basename(photo!));
      if (!chosen) throw new Error(`Photo not found: ${photo}`);

      logger.step(`Uploading reference image for "${name}"`);
      const url = await uploadLocalImage(chosen.buffer, imageFormat(chosen.file));
      const member: CastMember = { key, name, referenceImageUrl: url, appearance, referenceStrength: 0.9 };
      await upsertMember(member);
      logger.success(`"${name}" registered with a single reference image.`);
      logger.warn('Train a Soul ID with --photos <dir> when you have ~20 photos — consistency is much stronger.');
      return;
    }

    logger.step(`Uploading photos for "${name}"`);
    const files = await readPhotoDir(photos!);
    logger.detail(`${files.length} photos found`);
    const urls: string[] = [];
    for (const f of files) {
      urls.push(await uploadLocalImage(f.buffer, imageFormat(f.file)));
    }
    logger.success(`${urls.length} photos uploaded`);

    logger.step(`Training a Soul ID for "${name}" (typically 3-5 minutes)`);
    const soul = await trainSoulId(name, urls);
    await upsertMember({
      key,
      name,
      soulId: soul.id,
      referenceImageUrl: urls[0]!,
      appearance,
      referenceStrength: 0.9,
    });
    logger.success(`"${name}" registered with Soul ID ${soul.id}.`);
    logger.detail(`Use \`cast: [${key}]\` in a concept's shots.`);
  } finally {
    closeClients();
  }
}

async function cmdConcepts(): Promise<void> {
  const concepts = await listConcepts();
  if (concepts.length === 0) {
    logger.info('No concepts found in ./concepts.');
    return;
  }
  for (const c of concepts) {
    logger.info(`${c.id}  —  ${c.title}`);
    logger.detail(`    ${c.shots.length} shots · ${totalDuration(c)}s`);
  }
}

async function cmdMotions(): Promise<void> {
  try {
    const motions = await listMotions();
    logger.info(`${motions.length} motion presets available:`);
    for (const m of motions) {
      logger.detail(`  ${m.name}${m.description ? ` — ${m.description}` : ''}`);
    }
    logger.info('');
    logger.detail('Use a name in a concept shot as `motionPreset: <name>`.');
  } finally {
    closeClients();
  }
}

async function cmdDoctor(): Promise<void> {
  logger.step('Credentials');
  const status = configStatus();
  for (const [section, result] of Object.entries(status)) {
    if (result.ok) logger.success(`${section} configured`);
    else {
      logger.error(`${section} not configured`);
      for (const issue of result.issues) logger.detail(`    ${issue}`);
    }
  }

  logger.step('Local tooling');
  try {
    const { ffmpeg, ffprobe } = await assertFfmpegAvailable();
    logger.success(ffmpeg);
    logger.success(ffprobe);
  } catch (err) {
    logger.error((err as Error).message);
  }

  logger.step('Cast');
  const members = await loadCast();
  if (members.length === 0) logger.warn('No cast registered — videos would have no fixed characters.');
  for (const m of members) {
    if (m.soulId) logger.success(`${m.name} — Soul ID ${m.soulId}`);
    else logger.warn(`${m.name} — single reference image only`);
  }

  logger.step('Concepts');
  const concepts = await listConcepts();
  logger.success(`${concepts.length} valid concepts in ./concepts`);

  if (status.instagram.ok) {
    logger.step('Instagram');
    try {
      const quota = await checkPublishingQuota();
      logger.success(`reachable — ${quota.used}/${quota.cap} posts used in the last 24h`);
    } catch (err) {
      logger.error((err as Error).message);
    }
  }
}

main().catch((err: unknown) => {
  logger.error(err instanceof Error ? err.message : String(err));
  closeClients();
  process.exitCode = 1;
});
