# OpenAI streaming checks

Replay six HTTP 200 fixtures against an installed OpenAI Node SDK. Runs offline with Node.js 22+ and no API key.

| Regression | Before | After |
| --- | --- | --- |
| [Provider error](https://github.com/openai/openai-node/pull/2409) | 7.5.0 ignored it | 7.6.0 raised it |
| [Tool arguments](https://github.com/openai/openai-node/pull/2658) | 7.10.0 emitted three notifications | 7.12.1 emitted one |
| [Final event](https://github.com/openai/openai-node/issues/2725) | 7.16.0 dropped the finish reason | [7.17.0 preserved it](https://github.com/openai/openai-node/pull/2726) |

## Check your application

Run after dependency installation in the same isolated environment as your project tests.

```yaml
- uses: dimzfresh/canary-gate/checks/openai@a71b10bbcae91a23c24d35c3daa7654a6ad642dc
  with:
    project: .
```

```sh
node checks/openai/gate.mjs /path/to/installed/app
```

Exit codes are `0` for a match, `1` for unexpected event counts and `2` for an incomplete check. The fixtures never execute tools or call a model.

## Replay seven historical releases

```sh
cd checks/openai
npm ci --ignore-scripts
npm test
```

The matrix writes `report.json`. It passes when it reproduces both the historical bugs and their fixes. The application check requires one event or exception per case.
