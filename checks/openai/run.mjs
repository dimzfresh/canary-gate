import { cases } from './cases.mjs';

export async function inspect(packageName) {
  const sdk = await import(packageName);
  const OpenAI = sdk.OpenAI ?? sdk.default;
  const results = {};
  for (const { name, body, run, expected } of cases) {
    let requests = 0;
    const client = new OpenAI({
      apiKey: 'offline-only',
      baseURL: 'https://fixture.invalid/v1',
      maxRetries: 0,
      fetch: async () => {
        requests++;
        return new Response(body, { status: 200, headers: { 'Content-Type': 'text/event-stream' } });
      },
    });
    const actual = await run(client);
    if (requests !== 1) throw new Error(`${name}: expected one offline request`);
    results[name] = { expected, actual, pass: actual === expected };
  }
  return results;
}
