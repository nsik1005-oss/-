import { spawn } from 'node:child_process';
import { writeFile, mkdir } from 'node:fs/promises';
import path from 'node:path';
import { logger } from './logger.ts';

/**
 * Instagram's Reels encoder is strict and fails silently on odd inputs, so every
 * clip is re-encoded to one uniform spec before concatenation. Matching these
 * exactly is what keeps `media_publish` from erroring out with a bare code 24.
 */
export const REEL_SPEC = {
  width: 1080,
  height: 1920,
  fps: 30,
  videoCodec: 'libx264',
  pixelFormat: 'yuv420p',
  audioCodec: 'aac',
  audioRate: 44100,
  audioChannels: 2,
} as const;

export class FfmpegError extends Error {
  constructor(command: string, code: number | null, stderr: string) {
    const tail = stderr.trim().split('\n').slice(-12).join('\n');
    super(`${command} exited with code ${code}:\n${tail}`);
    this.name = 'FfmpegError';
  }
}

function run(bin: string, args: string[]): Promise<string> {
  return new Promise((resolve, reject) => {
    const child = spawn(bin, args);
    let stdout = '';
    let stderr = '';
    child.stdout.on('data', (d) => (stdout += d));
    child.stderr.on('data', (d) => (stderr += d));
    child.on('error', (err) => {
      const e = err as NodeJS.ErrnoException;
      if (e.code === 'ENOENT') {
        reject(new Error(`${bin} is not installed or not on PATH. Install ffmpeg and try again.`));
      } else reject(err);
    });
    child.on('close', (code) => {
      if (code === 0) resolve(stdout);
      else reject(new FfmpegError(bin, code, stderr));
    });
  });
}

export async function assertFfmpegAvailable(): Promise<{ ffmpeg: string; ffprobe: string }> {
  const [ffmpeg, ffprobe] = await Promise.all([
    run('ffmpeg', ['-version']).then((s) => s.split('\n')[0] ?? 'ffmpeg'),
    run('ffprobe', ['-version']).then((s) => s.split('\n')[0] ?? 'ffprobe'),
  ]);
  return { ffmpeg, ffprobe };
}

export async function probeDuration(file: string): Promise<number> {
  const out = await run('ffprobe', [
    '-v', 'error',
    '-show_entries', 'format=duration',
    '-of', 'default=noprint_wrappers=1:nokey=1',
    file,
  ]);
  const seconds = Number.parseFloat(out.trim());
  if (!Number.isFinite(seconds)) throw new Error(`Could not read duration of ${file}`);
  return seconds;
}

export async function downloadTo(url: string, dest: string): Promise<void> {
  await mkdir(path.dirname(dest), { recursive: true });
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Download failed (${res.status} ${res.statusText}) for ${url}`);
  await writeFile(dest, Buffer.from(await res.arrayBuffer()));
}

/**
 * Normalizes one generated clip to REEL_SPEC and trims it to its target length.
 *
 * Clips arrive at whatever length the DoP model produced, in whatever aspect the
 * keyframe had. `scale` + `pad` letterboxes rather than crops, so a subject's
 * head never gets cut off by an automated pass nobody is watching.
 */
export async function normalizeClip(input: string, output: string, targetSeconds: number): Promise<void> {
  const { width, height, fps } = REEL_SPEC;
  const vf = [
    `scale=${width}:${height}:force_original_aspect_ratio=decrease`,
    `pad=${width}:${height}:(ow-iw)/2:(oh-ih)/2:color=black`,
    `fps=${fps}`,
    'setsar=1',
  ].join(',');

  await mkdir(path.dirname(output), { recursive: true });
  // Every input must be declared before any output option, so both -i flags
  // come first and all encoding settings follow.
  await run('ffmpeg', [
    '-y',
    '-i', input,
    // Silent stereo track on every clip: concat needs a uniform stream layout,
    // and clips without audio would otherwise desync the whole timeline.
    '-f', 'lavfi', '-i', `anullsrc=channel_layout=stereo:sample_rate=${REEL_SPEC.audioRate}`,
    '-map', '0:v:0',
    '-map', '1:a:0',
    '-t', String(targetSeconds),
    // anullsrc is infinite; -shortest keeps a clip that is briefer than the
    // target from being padded out with silence.
    '-shortest',
    '-vf', vf,
    '-c:v', REEL_SPEC.videoCodec,
    '-pix_fmt', REEL_SPEC.pixelFormat,
    '-profile:v', 'high',
    '-level', '4.1',
    '-preset', 'medium',
    '-crf', '20',
    '-r', String(fps),
    '-c:a', REEL_SPEC.audioCodec,
    '-b:a', '128k',
    '-ar', String(REEL_SPEC.audioRate),
    '-ac', String(REEL_SPEC.audioChannels),
    '-movflags', '+faststart',
    output,
  ]);
}

/** Concatenates normalized clips. Safe because every input already shares one spec. */
export async function concatClips(clips: string[], workDir: string, output: string): Promise<void> {
  if (clips.length === 0) throw new Error('Nothing to concatenate.');
  const listFile = path.join(workDir, 'concat.txt');
  await mkdir(workDir, { recursive: true });
  await writeFile(
    listFile,
    clips.map((c) => `file '${path.resolve(c).replace(/'/g, "'\\''")}'`).join('\n'),
    'utf8',
  );
  await run('ffmpeg', [
    '-y',
    '-f', 'concat',
    '-safe', '0',
    '-i', listFile,
    '-c', 'copy',
    '-movflags', '+faststart',
    output,
  ]);
}

/** Mixes a music bed under the cut, trimmed to the video and faded out at the tail. */
export async function addMusic(
  video: string,
  music: string,
  output: string,
  volume: number,
): Promise<void> {
  const duration = await probeDuration(video);
  const fadeStart = Math.max(0, duration - 1.5);
  await run('ffmpeg', [
    '-y',
    '-i', video,
    '-stream_loop', '-1', '-i', music,
    '-filter_complex',
    `[1:a]volume=${volume},afade=t=out:st=${fadeStart.toFixed(2)}:d=1.5[music]`,
    '-map', '0:v:0',
    '-map', '[music]',
    '-c:v', 'copy',
    '-c:a', REEL_SPEC.audioCodec,
    '-b:a', '128k',
    '-ar', String(REEL_SPEC.audioRate),
    '-ac', String(REEL_SPEC.audioChannels),
    '-t', String(duration),
    '-movflags', '+faststart',
    output,
  ]);
}

export async function reportFinalCut(file: string): Promise<{ seconds: number }> {
  const seconds = await probeDuration(file);
  logger.detail(`final cut: ${seconds.toFixed(1)}s @ ${REEL_SPEC.width}x${REEL_SPEC.height} ${REEL_SPEC.fps}fps`);
  return { seconds };
}
