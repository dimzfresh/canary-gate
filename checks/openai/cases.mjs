// Minimal, synthetic SSE frames for documented openai-node regressions.
const request = {
  model: 'fixture',
  messages: [{ role: 'user', content: 'Look up the weather' }],
};

function chunk(delta, finish_reason = null) {
  return {
    id: 'case', model: request.model, created: 1, object: 'chat.completion.chunk',
    choices: [{ index: 0, delta, finish_reason }],
  };
}

const frame = (value) => 'data: ' + JSON.stringify(value);
const complete = frame(chunk({}, 'stop'));
const start = frame(chunk({ role: 'assistant', content: 'Ready' }));

async function finishCount(client) {
  const stream = await client.chat.completions.create({ ...request, stream: true });
  let count = 0;
  for await (const part of stream) {
    if (part.choices?.[0]?.finish_reason === 'stop') count++;
  }
  return count;
}

function toolFrames(trailing) {
  const tool = {
    index: 0, id: 'lookup', type: 'function',
    function: { name: 'weather', arguments: '{"city":"London"}' },
  };
  const annotation = {
    id: '', object: '', created: 0, model: '', usage: null,
    choices: [{ index: 0, finish_reason: null, content_filter_results: {} }],
  };
  return [
    frame(chunk({ role: 'assistant', tool_calls: [tool] })),
    frame(chunk({}, 'tool_calls')),
    ...Array(trailing).fill(frame(annotation)),
    'data: [DONE]', '',
  ].join('\n\n');
}

async function toolCount(client) {
  const stream = client.chat.completions.stream(request);
  let count = 0;
  stream.on('tool_calls.function.arguments.done', () => count++);
  await stream.done();
  return count;
}

export const cases = [
  ...[['blank-line', '\n\n'], ['single-lf', '\n'], ['eof', '']].map(([name, suffix]) => ({
    name, body: start + '\n\n' + complete + suffix, run: finishCount, expected: 1,
  })),
  ...[0, 2].map(n => ({
    name: 'annotations-' + n, body: toolFrames(n), run: toolCount, expected: 1,
  })),
];

async function errorCount(client) {
  try {
    await finishCount(client);
    return 0;
  } catch (error) {
    if (error.error?.message === 'fixture failure') return 1;
    throw error;
  }
}

cases.push({
  name: 'provider-error',
  body: 'event: error\ndata: {"message":"fixture failure"}\n\n',
  run: errorCount, expected: 1,
});
