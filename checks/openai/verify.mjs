import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdirSync, readFileSync, writeFileSync, mkdtempSync, rmSync, symlinkSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { cases } from './cases.mjs';
import { inspect } from './run.mjs';

const expected = {
  errorbefore: [1, 0, 0, 1, 3, 0],
  errorfixed:  [1, 0, 0, 1, 3, 1],
  toolsbefore: [1, 0, 0, 1, 3, 1],
  toolsfixed:  [1, 0, 0, 1, 1, 1],
  before:      [1, 0, 0, 1, 1, 1],
  fixed:       [1, 1, 1, 1, 1, 1],
  recent:      [1, 1, 1, 1, 1, 1],
};

const rows = {};
for (const [alias, values] of Object.entries(expected)) {
  const { version } = JSON.parse(readFileSync(`node_modules/${alias}/package.json`));
  const results = await inspect(alias);
  const counts = Object.values(results).map(r => r.actual);
  assert.deepEqual(counts, values, version);
  rows[version] = results;
}

const summary = [
  '### OpenAI Node SDK · observed event counts',
  '',
  '| Version | ' + cases.map(c => c.name).join(' | ') + ' |',
  '|---|' + '---:|'.repeat(cases.length),
  ...Object.entries(rows).map(([version, results]) =>
    '| ' + version + ' | ' + Object.values(results).map(c => c.actual).join(' | ') + ' |'),
  '',
  'Expected one event per case. Historical failures must remain reproducible.',
].join('\n');
console.log(summary);
writeFileSync('report.json', JSON.stringify(rows, null, 2) + '\n');
if (process.env.GITHUB_STEP_SUMMARY) {
  writeFileSync(process.env.GITHUB_STEP_SUMMARY, summary, { flag: 'a' });
}

// Exercise project resolution and CLI exit codes separately from the ESM matrix.
for (const [alias, code] of [['before', 1], ['fixed', 0], [null, 2]]) {
  const dir = mkdtempSync(join(tmpdir(), 'sdk-check-'));
  try {
    if (alias) {
      mkdirSync(join(dir, 'node_modules'));
      symlinkSync(resolve('node_modules', alias), join(dir, 'node_modules/openai'), 'dir');
    }
    const result = spawnSync(process.execPath, ['gate.mjs', dir], { encoding: 'utf8' });
    assert.equal(result.status, code, result.stderr || result.stdout);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}
