#!/usr/bin/env node
import { make } from './pipeline.ts';
import { listConcepts, totalDuration } from './concept.ts';
import { listMotions, closeClients } from './higgsfield.ts';
import { assertFfmpegAvailable } from './ffmpeg.ts';
import { configStatus } from './config.ts';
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
hixfield — generate multi-shot vertical videos with Higgsfield

  npm run make -- --concept <id>              generate and assemble a video
  npm run make -- --concept <id> --plan-only  validate only; generates nothing

  npm run concepts    list available concepts
  npm run motions     list Higgsfield motion presets
  npm run doctor      check credentials and local tooling

make flags:
  --concept <id>   concept id or path to a .yaml file   (required)
  --plan-only      validate the concept without calling the API
  --fresh          ignore checkpoints and regenerate every shot
  --run-id <id>    resume a specific previous run

Output is written to out/<concept>/<run-id>/ as a 1080x1920 H.264 mp4,
with the caption text beside it. Nothing is uploaded anywhere.
`;

async function main(): Promise<void> {
  const argv = process.argv.slice(2);
  const command = argv[0];
  const flags = parseArgs(argv.slice(1));

  switch (command) {
    case 'make':
      return cmdMake(flags);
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
  if (bool(flags, 'help') || bool(flags, 'h')) {
    console.log(USAGE);
    return;
  }

  const concept = str(flags, 'concept') ?? flags._[0];
  if (!concept) throw new Error('--concept is required. Run `npm run concepts` to see the options.');

  await make({
    concept,
    planOnly: bool(flags, 'plan-only'),
    fresh: bool(flags, 'fresh'),
    runId: str(flags, 'run-id'),
  });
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
  if (status.higgsfield.ok) logger.success('higgsfield configured');
  else {
    logger.error('higgsfield not configured');
    for (const issue of status.higgsfield.issues) logger.detail(`    ${issue}`);
  }

  logger.step('Local tooling');
  try {
    const { ffmpeg, ffprobe } = await assertFfmpegAvailable();
    logger.success(ffmpeg);
    logger.success(ffprobe);
  } catch (err) {
    logger.error((err as Error).message);
  }

  logger.step('Concepts');
  const concepts = await listConcepts();
  logger.success(`${concepts.length} valid concepts in ./concepts`);
}

main().catch((err: unknown) => {
  logger.error(err instanceof Error ? err.message : String(err));
  closeClients();
  process.exitCode = 1;
});
