import { readFile, writeFile, mkdir } from 'node:fs/promises';
import path from 'node:path';

/**
 * Generation is the expensive, slow part of a run. Every completed shot is
 * checkpointed here so a failure in a later step — a bad music path, an expired
 * Instagram token — can be fixed and resumed without paying to regenerate
 * footage that already exists.
 */
export interface ShotArtifacts {
  keyframeUrl?: string;
  clipUrl?: string;
  localClip?: string;
  normalizedClip?: string;
}

export interface RunState {
  conceptId: string;
  startedAt: string;
  shots: Record<string, ShotArtifacts>;
  finalCut?: string;
  hostedUrl?: string;
  publishedMediaId?: string;
}

export class RunStore {
  readonly dir: string;
  private readonly file: string;
  private state: RunState;

  private constructor(dir: string, state: RunState) {
    this.dir = dir;
    this.file = path.join(dir, 'run.json');
    this.state = state;
  }

  static async open(conceptId: string, runId: string, fresh: boolean): Promise<RunStore> {
    const dir = path.resolve('out', conceptId, runId);
    await mkdir(dir, { recursive: true });
    const file = path.join(dir, 'run.json');

    let state: RunState = { conceptId, startedAt: new Date().toISOString(), shots: {} };
    if (!fresh) {
      try {
        state = JSON.parse(await readFile(file, 'utf8')) as RunState;
      } catch {
        // No prior run, or an unreadable one — start clean.
      }
    }
    return new RunStore(dir, state);
  }

  get value(): Readonly<RunState> {
    return this.state;
  }

  shot(id: string): ShotArtifacts {
    return this.state.shots[id] ?? {};
  }

  async recordShot(id: string, patch: ShotArtifacts): Promise<void> {
    this.state.shots[id] = { ...this.shot(id), ...patch };
    await this.flush();
  }

  async record(patch: Partial<RunState>): Promise<void> {
    this.state = { ...this.state, ...patch };
    await this.flush();
  }

  pathTo(...segments: string[]): string {
    return path.join(this.dir, ...segments);
  }

  private async flush(): Promise<void> {
    await writeFile(this.file, `${JSON.stringify(this.state, null, 2)}\n`, 'utf8');
  }
}

export function newRunId(): string {
  return new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
}
