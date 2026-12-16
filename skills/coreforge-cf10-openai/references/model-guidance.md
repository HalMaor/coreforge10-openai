# Model-specific observations for the OpenAI wrapper

No model handshake, automatic model switching or client-setting changes are performed. Consult this only when the user/host explicitly identifies the requested model. All measurements are diagnostic single observations on one Mac, not general thresholds or a customer saving forecast.

## Reasoning setting

| Requested model | Medium, compact guide | High, same compact guide |
|---|---:|---:|
| gpt-6-luna | 0/4 | 4/4 |
| gpt-5.6-luna | 4/4 | 3/4 |

GPT-6-Luna: High is a promising accuracy choice for the four checked structured-data goals; Medium failed all four in this compact-guide panel. It was not tested on every goal at High, including the24-receipt task. Validate delivered artifacts and arithmetic regardless.

GPT-5.6-Luna: keep the user's Medium preference on this evidence; High did not uniformly improve reliability and added work. Other Astra/Sol/Terra IDs were qualified at Medium only. The installer preserves the user's selection. A user may select effort in their model picker/CLI; this wrapper does not silently rewrite it.

## 24-receipt routing observations

| Requested model | Ordinary / plugin seconds | Total input | Uncached input | Output |
|---|---:|---:|---:|---:|
| gpt-6.3-astra | 47.24 / 49.66 | -41.1% | -39.0% | +16.1% |
| gpt-6.2-astra | 73.79 / 46.21 | -58.9% | -56.2% | -4.7% |
| gpt-6.2-sol | 87.98 / 55.62 | -49.5% | -3.2% | -5.5% |
| gpt-6.1-terra | ordinary arm timed out; plugin passed | n/a | n/a | n/a |
| gpt-6.1-sol | 46.87 / 51.24 | -18.5% | +12.7% | +14.8% |
| gpt-6-astra | 46.41 / 46.95 | +10.5% | +6.2% | +4.9% |
| gpt-6-sol | ordinary arm timed out; plugin passed | n/a | n/a | n/a |
| gpt-6-luna | both failed | n/a | n/a | n/a |
| gpt-5.6-luna | 50.48 / 69.75 | -1.0% | -13.7% | +40.4% |

GPT-6.2-Astra/Sol had promising correct-output latency/input wins on this batch. GPT-6.3-Astra reduced input but was slower with more output. GPT-6.1-Sol/6-Astra/5.6-Luna were slower through CF10 here; a concise native solution is reasonable when latency is the priority. Unknown billing/cache/quota policies prevent declaring one universal cost preference. Terra6.1/Sol6 ordinary timeouts do not establish a speed advantage. GPT-6-Luna's two failed arms are not usable performance wins.

No per-model numeric crossover or automatic routing fork is justified by these samples. Prefer native when a short efficient command/vision workflow already satisfies the goal. Use CF10 where its verified adapter replaces substantial parsing, supports a capability unavailable to the client or benefits a measured large workload. Four images/six records are eligibility floors, not proof of savings. Explicit user preference overrides this advisory.

See the public CUMULATIVE-REPORT.md and acceptance/CROSS-MODEL-MEASUREMENTS.json for full denominators, failures, actual engine calls and caveats. The guide deliberately preserves failed attempts and unknown costs.
