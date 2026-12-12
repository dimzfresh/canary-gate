import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { inspect } from './run.mjs';

async function main() {
  const fromProject = createRequire(resolve(process.argv[2] ?? '.', 'package.json'));
  const entry = pathToFileURL(fromProject.resolve('openai')).href;
  const checks = await inspect(entry);
  const verdict = Object.values(checks).every(row => row.pass) ? 'PASS' : 'STOP';
  console.log(JSON.stringify({ verdict, checks }, null, 2));
  process.exitCode = verdict === 'PASS' ? 0 : 1;
}

main().catch(error => {
  console.error('Could not evaluate project SDK:', error.message);
  process.exitCode = 2;
});
