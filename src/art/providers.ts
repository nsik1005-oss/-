/**
 * Image generation sits behind this interface because the provider is not
 * settled: Nano Banana is Google's model that Higgsfield resells, OpenAI is
 * metered with no subscription, and the right answer may change with a promo.
 * The pipeline should never have to care.
 */
export interface ImageProvider {
  readonly name: string;
  /** Returns the encoded image bytes. Throws with the provider's own message. */
  generate(prompt: string): Promise<Buffer>;
}

class ProviderError extends Error {
  constructor(provider: string, status: number, body: string) {
    super(`${provider} returned ${status}: ${body.slice(0, 400)}`);
    this.name = 'ProviderError';
  }
}

/** Retries transport faults and rate limits only. A rejected request is not billed. */
async function post(url: string, init: RequestInit, provider: string): Promise<unknown> {
  let lastError: Error | undefined;

  for (let attempt = 0; attempt < 3; attempt++) {
    if (attempt > 0) await new Promise((r) => setTimeout(r, 2000 * 2 ** (attempt - 1)));

    let response: Response;
    try {
      response = await fetch(url, init);
    } catch (err) {
      lastError = err as Error;
      continue;
    }

    if (response.ok) return response.json();

    const body = await response.text();
    // 4xx other than 429 will not become ok by asking again.
    if (response.status !== 429 && response.status < 500) {
      throw new ProviderError(provider, response.status, body);
    }
    lastError = new ProviderError(provider, response.status, body);
  }

  throw lastError ?? new Error(`${provider}: request failed`);
}

/**
 * gpt-image-2 accepts arbitrary sizes whose sides divide by 16, so 1088x1360 is
 * a true 4:5 and only needs scaling down to the card. gpt-image-1 offers 2:3 at
 * best and gets cropped.
 */
export function openai(apiKey: string, model = 'gpt-image-2'): ImageProvider {
  const size = model.startsWith('gpt-image-1') ? '1024x1536' : '1088x1360';

  return {
    name: `openai/${model}`,
    async generate(prompt) {
      const json = (await post(
        'https://api.openai.com/v1/images/generations',
        {
          method: 'POST',
          headers: { 'content-type': 'application/json', authorization: `Bearer ${apiKey}` },
          body: JSON.stringify({
            model,
            prompt,
            size,
            quality: process.env.ART_QUALITY ?? 'medium',
            output_format: 'png',
            n: 1,
          }),
        },
        'openai',
      )) as { data?: { b64_json?: string }[] };

      const b64 = json.data?.[0]?.b64_json;
      if (!b64) throw new Error('openai: response carried no image data');
      return Buffer.from(b64, 'base64');
    },
  };
}

/**
 * Nano Banana, direct. Going through Google rather than a reseller drops the
 * subscription and leaves only metered usage. The model id moves often enough
 * that it stays configurable.
 */
export function gemini(apiKey: string, model = 'gemini-2.5-flash-image'): ImageProvider {
  return {
    name: `gemini/${model}`,
    async generate(prompt) {
      const json = (await post(
        `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`,
        {
          method: 'POST',
          headers: { 'content-type': 'application/json', 'x-goog-api-key': apiKey },
          body: JSON.stringify({ contents: [{ parts: [{ text: prompt }] }] }),
        },
        'gemini',
      )) as {
        candidates?: { content?: { parts?: { inlineData?: { data?: string } }[] } }[];
      };

      const part = json.candidates?.[0]?.content?.parts?.find((p) => p.inlineData?.data);
      if (!part?.inlineData?.data) throw new Error('gemini: response carried no image data');
      return Buffer.from(part.inlineData.data, 'base64');
    },
  };
}

/** Reads the provider from the environment, naming the variable that is missing. */
export function providerFromEnv(): ImageProvider {
  const choice = process.env.ART_PROVIDER ?? 'openai';

  if (choice === 'openai') {
    const key = process.env.OPENAI_API_KEY;
    if (!key) throw new Error('OPENAI_API_KEY is not set. See .env.example.');
    return openai(key, process.env.ART_MODEL);
  }

  if (choice === 'gemini') {
    const key = process.env.GEMINI_API_KEY;
    if (!key) throw new Error('GEMINI_API_KEY is not set. See .env.example.');
    return gemini(key, process.env.ART_MODEL);
  }

  throw new Error(`Unknown ART_PROVIDER "${choice}". Use "openai" or "gemini".`);
}
