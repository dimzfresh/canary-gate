# Streaming contract · OpenAI Node

**7 pinned releases · 6 checks · 0 API calls**

Run against an application's installed `openai` package before promoting an SDK update. Each fixture is an in-memory HTTP 200 response. The real SDK must surface the expected terminal event or exception exactly once.

| Regression | Observed before | Observed after | Reference |
| --- | --- | --- | --- |
| Named provider error | 7.5.0 swallowed the error | 7.6.0 raised it | [#2409](https://github.com/openai/openai-node/pull/2409) |
| Two trailing annotations | 7.10.0 emitted three argument-complete events | 7.12.1 emitted one | [#2658](https://github.com/openai/openai-node/pull/2658) |
| Missing final blank line | 7.16.0 dropped the finish reason | 7.17.0 preserved it | [#2725](https://github.com/openai/openai-node/issues/2725) · [#2726](https://github.com/openai/openai-node/pull/2726) |

## Use in CI

Run after dependency installation on Linux with Node.js 22 or later. Pin the action to a reviewed SHA for deployment jobs.

```yaml
- uses: dimzfresh/canary-gate/checks/openai@main
  with:
    project: .
```

## CLI

```sh
node checks/openai/gate.mjs /path/to/installed/app
```

| Exit | Result |
| ---: | --- |
| 0 | All six checks passed |
| 1 | Unexpected event count |
| 2 | Missing SDK or check could not complete |

The CLI loads the installed package from the project. Run it in the same isolated environment used for other project tests. No API credentials are needed.

## Reproduce the historical matrix

```sh
cd checks/openai
npm ci --ignore-scripts
npm test
```

The matrix is a characterization test. It passes when known failures and fixes match the pinned observations. The application check blocks on any mismatch with the contract. The matrix also exercises both CLI decisions and missing dependencies.

Both normal framing and zero trailing annotations are controls. The remaining fixtures cover one newline at EOF, no newline at EOF, two annotations after a tool call and a named SSE error. The framing checks require tolerance of incomplete delimiters. The repeated event is an SDK notification. No tools are executed. This check measures SDK behavior only, with no live model or gateway traffic.
