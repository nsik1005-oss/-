import path from 'node:path';
import { access, writeFile } from 'node:fs/promises';
import { loadConcept, totalDuration, REEL_MIN_SECONDS, REEL_MAX_SECONDS, type Concept } from './concept.ts';
import { generateKeyframe, generateClip, motionResolver, closeClients } from './higgsfield.ts';
import {
  assertFfmpegAvailable,
  downloadTo,
  normalizeClip,
  concatClips,
  addMusic,
  reportFinalCut,
} from './ffmpeg.ts';
import { buildCaption } from './caption.ts';
import { RunStore, newRunId } from './state.ts';
import { logger } from './logger.ts';

export interface MakeOptions {
  concept: string;
  /** Validate the concept only — generates nothing and costs nothing. */
  planOnly: boolean;
  /** Ignore checkpoints and regenerate every shot. */
  fresh: boolean;
  /** Reuse a previous run directory instead of starting a new one. */
  runId?: string;
}

export async function make(options: MakeOptions): Promise<void> {
  const concept = await loadConcept(options.concept);
  const caption = buildCaption(concept);

  printPlan(concept, caption);
  warnOnLength(concept);

  // A missing music bed is fatal for a real run but shouldn't block validation —
  // people write concepts before they have picked a track.
  const musicMissing = concept.music ? !(await fileExists(concept.music)) : false;

  if (options.planOnly) {
    if (musicMissing) {
      logger.warn(`Music file not found: ${concept.music}. Add it before a real run, or drop the \`music:\` line.`);
    }
    logger.success('Plan is valid. Nothing was generated (--plan-only).');
    return;
  }

  if (musicMissing) {
    throw new Error(
      `Music file not found: ${concept.music}. Fix the \`music:\` path in the concept, or remove it for a silent cut.`,
    );
  }

  logger.plan(3);

  logger.step('Checking local tooling');
  const { ffmpeg } = await assertFfmpegAvailable();
  logger.detail(ffmpeg);
  logger.success('ffmpeg and ffprobe are available');

  const store = await RunStore.open(concept.id, options.runId ?? newRunId(), options.fresh);
  logger.detail(`run directory: ${path.relative(process.cwd(), store.dir)}`);

  try {
    logger.step(`Generating ${concept.shots.length} shots`);
    const resolveMotion = await motionResolver();
    const normalized: string[] = [];

    for (const [index, shot] of concept.shots.entries()) {
      const label = `shot ${index + 1}/${concept.shots.length} "${shot.id}"`;
      const saved = store.shot(shot.id);

      let keyframeUrl = saved.keyframeUrl;
      if (keyframeUrl) {
        logger.detail(`${label}: reusing checkpointed keyframe`);
      } else {
        logger.info(`${label}: keyframe…`);
        keyframeUrl = await generateKeyframe(shot, concept.lookbook);
        await store.recordShot(shot.id, { keyframeUrl });
      }

      let clipUrl = saved.clipUrl;
      if (clipUrl) {
        logger.detail(`${label}: reusing checkpointed clip`);
      } else {
        logger.info(`${label}: animating (${shot.model})…`);
        clipUrl = await generateClip(shot, keyframeUrl, resolveMotion(shot.motionPreset));
        await store.recordShot(shot.id, { clipUrl });
      }

      const localClip = store.pathTo('raw', `${shot.id}.mp4`);
      await downloadTo(clipUrl, localClip);

      const normalizedClip = store.pathTo('normalized', `${shot.id}.mp4`);
      await normalizeClip(localClip, normalizedClip, shot.duration);
      await store.recordShot(shot.id, { localClip, normalizedClip });
      normalized.push(normalizedClip);
      logger.success(`${label} ready (${shot.duration}s)`);
    }

    logger.step('Assembling the cut');
    const silent = store.pathTo('cut-silent.mp4');
    await concatClips(normalized, store.pathTo('work'), silent);

    let finalCut = silent;
    if (concept.music) {
      const scored = store.pathTo(`${concept.id}.mp4`);
      await addMusic(silent, path.resolve(concept.music), scored, concept.musicVolume);
      finalCut = scored;
      logger.success('music bed mixed in');
    } else {
      logger.warn('No music in this concept — the cut will be silent.');
    }

    await store.record({ finalCut });
    await reportFinalCut(finalCut);

    // A caption sidecar so a hand-upload doesn't mean rewriting the copy.
    let captionFile: string | undefined;
    if (caption) {
      captionFile = store.pathTo('caption.txt');
      await writeFile(captionFile, `${caption}\n`, 'utf8');
    }

    logger.info('');
    logger.success('Done.');
    logger.link('video  ', path.relative(process.cwd(), finalCut));
    if (captionFile) logger.link('caption', path.relative(process.cwd(), captionFile));
  } finally {
    closeClients();
  }
}

function warnOnLength(concept: Concept): void {
  const total = totalDuration(concept);
  if (total < REEL_MIN_SECONDS || total > REEL_MAX_SECONDS) {
    logger.warn(
      `Total length is ${total}s. Instagram only surfaces ${REEL_MIN_SECONDS}-${REEL_MAX_SECONDS}s videos ` +
        `in the Reels tab, so this one would post as a regular video.`,
    );
  }
}

async function fileExists(file: string): Promise<boolean> {
  try {
    await access(path.resolve(file));
    return true;
  } catch {
    return false;
  }
}

function printPlan(concept: Concept, caption: string): void {
  logger.info('');
  logger.info(`${concept.title}  (${concept.id})`);
  logger.detail(`${concept.shots.length} shots · ${totalDuration(concept)}s · 1080x1920`);
  for (const [i, shot] of concept.shots.entries()) {
    logger.detail(`  ${i + 1}. ${shot.id} — ${shot.duration}s — ${shot.model}`);
  }
  if (caption) {
    logger.info('');
    logger.detail('caption preview:');
    for (const line of caption.split('\n')) logger.detail(`  ${line}`);
  }
}
