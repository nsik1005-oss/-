import path from 'node:path';
import { access } from 'node:fs/promises';
import { loadConcept, totalDuration, type Concept } from './concept.ts';
import { loadCast, resolveShotCast, warnOnWeakConsistency, type CastMember } from './cast.ts';
import { generateKeyframe, generateClip, motionResolver, closeClients } from './higgsfield.ts';
import {
  assertFfmpegAvailable,
  downloadTo,
  normalizeClip,
  concatClips,
  addMusic,
  reportFinalCut,
} from './ffmpeg.ts';
import { publishToPublicUrl, verifyPubliclyReachable } from './hosting.ts';
import {
  createReelContainer,
  waitForContainer,
  publishContainer,
  checkPublishingQuota,
  permalinkFor,
} from './instagram.ts';
import { buildCaption } from './caption.ts';
import { RunStore, newRunId } from './state.ts';
import { logger } from './logger.ts';

export interface MakeOptions {
  concept: string;
  /** Generate and assemble, but stop before touching Instagram. */
  dryRun: boolean;
  /** Skip generation entirely and only validate the concept and cast. */
  planOnly: boolean;
  /** Ignore checkpoints and regenerate every shot. */
  fresh: boolean;
  /** Reuse a previous run directory instead of starting a new one. */
  runId?: string;
  shareToFeed: boolean;
}

export async function make(options: MakeOptions): Promise<void> {
  const concept = await loadConcept(options.concept);
  const roster = await loadCast();

  // Resolve the whole cast up front. A typo in shot 6 should fail in the first
  // second of the run, not after five paid generations.
  const shotCast = new Map<string, CastMember[]>();
  for (const shot of concept.shots) {
    shotCast.set(shot.id, resolveShotCast(shot.cast, roster));
  }
  const involved = [...new Set([...shotCast.values()].flat())];
  warnOnWeakConsistency(involved);

  const caption = buildCaption(concept);
  printPlan(concept, shotCast, caption);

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

  logger.plan(options.dryRun ? 4 : 7);

  logger.step('Checking local tooling');
  const { ffmpeg } = await assertFfmpegAvailable();
  logger.detail(ffmpeg);
  logger.success('ffmpeg and ffprobe are available');

  // Fail on Instagram problems before spending money on generation.
  if (!options.dryRun) {
    const quota = await checkPublishingQuota();
    logger.detail(`Instagram publishing quota: ${quota.used}/${quota.cap} used in the last 24h`);
  }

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
        keyframeUrl = await generateKeyframe(shot, shotCast.get(shot.id)!, concept.lookbook);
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
      logger.warn('No music in this concept — the Reel will be silent.');
    }
    await store.record({ finalCut });
    await reportFinalCut(finalCut);
    logger.success(`cut saved to ${path.relative(process.cwd(), finalCut)}`);

    if (options.dryRun) {
      logger.step('Stopping before publish (--dry-run)');
      logger.info('Review the file above, then publish this exact run with:');
      logger.detail(`  npm run make -- --concept ${concept.id} --run-id ${path.basename(store.dir)}`);
      return;
    }

    logger.step('Hosting the video at a public URL');
    const hostedUrl = await publishToPublicUrl(finalCut, `reels/${concept.id}`);
    await verifyPubliclyReachable(hostedUrl);
    await store.record({ hostedUrl });
    logger.success('video is publicly reachable');

    logger.step('Creating the Instagram container');
    const containerId = await createReelContainer({
      videoUrl: hostedUrl,
      caption,
      shareToFeed: options.shareToFeed,
    });
    await waitForContainer(containerId);
    logger.success('Instagram finished transcoding');

    logger.step('Publishing');
    const mediaId = await publishContainer(containerId);
    await store.record({ publishedMediaId: mediaId });
    logger.success(`published as media ${mediaId}`);
    logger.link('→', permalinkFor(mediaId));
  } finally {
    closeClients();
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

function printPlan(concept: Concept, shotCast: Map<string, CastMember[]>, caption: string): void {
  logger.info('');
  logger.info(`${concept.title}  (${concept.id})`);
  logger.detail(`${concept.shots.length} shots · ${totalDuration(concept)}s · 1080x1920`);
  for (const [i, shot] of concept.shots.entries()) {
    const names = shotCast.get(shot.id)!.map((m) => m.name).join(' + ') || 'product only';
    logger.detail(`  ${i + 1}. ${shot.id} — ${shot.duration}s — ${names}`);
  }
  logger.info('');
  logger.detail('caption preview:');
  for (const line of caption.split('\n')) logger.detail(`  ${line}`);
}
