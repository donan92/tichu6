# PyTorch GPU teacher and small-policy distillation

## 직접 실행하는 로컬 학습

`npm run bot:train -- --profile full --device mps --actors 16`으로 현재 모델을
새 데이터에서 학습·검증할 수 있습니다. LLM/API나 이전 비공개 학습 파일이 필요하지
않습니다. macOS 지원 범위, 준비·작은 실행·진행 조회·결과 해석은
[로컬 학습 안내](../local/README.md)를 참고하세요.

New profiles and matched comparison: [IMPROVEMENT.md](IMPROVEMENT.md).
Decline investigation: [RETROSPECTIVE.md](RETROSPECTIVE.md). New declaration
coverage experiment: [CALL_SCENARIOS.md](CALL_SCENARIOS.md).
Full-policy outcome comparison: [INCUMBENT_CONTINUATION_STUDY.md](INCUMBENT_CONTINUATION_STUDY.md).
Research objective and strategy freedom: [STRATEGY_OBJECTIVE.md](STRATEGY_OBJECTIVE.md).
The protocol below describes the original frozen experiment; schema-2 defaults
are instrumented and have an explicit opponent schedule. Resume each live run
from its recorded frozen source, never from an edited checkout.

Separate exploratory experiment, explicitly authorized after the original
six-model comparison started. This does not modify that comparison's hypotheses,
checkpoints or sealed test decks. No production deployment is performed.

## Hardware and selection

Measured locally on M4 Max (16 CPU cores:12 performance +4 efficiency;40 GPU
cores;64GiB unified memory). PyTorch2.15.0 / Python3.14.3, managed by uv.lock.
A 221→2048→2048→1024→1 tanh teacher has6,750,209 parameters. A student with
221→128→128→64→1 has53,249 parameters, matching the existing JS runtime model.

`benchmark.py` measured synchronized operations after warm-up,30 repetitions,
two CPU intra-op threads. These are kernel timings, not game throughput:

| Work                                |      CPU | Metal GPU |
| ----------------------------------- | -------: | --------: |
| Small model,64 candidate inference  |  0.081ms |   0.568ms |
| Small model,32-row update           |  0.274ms |   0.927ms |
| Large model,512 candidate inference |  5.759ms |   1.260ms |
| Large model,2048-row update         | 45.639ms |   8.342ms |

The GPU is worthwhile for the larger model/batches. The existing JS comparison
uses six independent CPU worker threads; this experiment adds a GPU learner and
12 bounded Node game actors. Nothing is inferred about speed or strength merely
from GPU usage or parameter count. MPS availability is required; no silent
fallback. Other applications are not stopped or reprioritized.

## Learning protocol and data separation

- The shared JS engine remains authoritative. Actors generate fresh synthetic
  games; no production requests or private human records are read. Neural
  features are the acting hand, public counts and the last128 public events.
- Warm-up:1,000 production-heuristic rounds. Up to32 reservoir-sampled choices
  per round provide a chosen and alternative action row, with targets±0.1.
  This is heuristic imitation, not evidence of superhuman play.
- Then DMC: self-play and production/baseline/declaring opponents, epsilon0.1;
  actual terminal team margin/1,000. Replay is capped at65,536 rows. Four
  2,048-row updates per accepted round; Adam0.0001, gradient clipping5.
  Replay is cleared between imitation and DMC rewards. Async actors can span
  policy updates, so this is exploratory off-policy MC, not the paired original
  experiment. A single teacher seed is a limitation.
- Online distillation: the student learns detached current-teacher Q values
  on the same sampled legal state/action rows, Adam0.0003. The teacher never
  receives student gradients. Student imitation loss is not a strength metric.
- Warm-up completion and every two hours trigger separate256 mirrored-pair
  validation for both models. Actors pause training while evaluation is active;
  evaluation rows never enter replay. Models have separate best checkpoints.
- At the original24-hour deadline, finish in-flight rounds, validate and freeze
  teacher/student by validation mean. A new sealed namespace tests1,000 pairs
  each against production, baseline, declaring bots and one/two-model mixed
  teams. Results are round margins, not whole-match win rates. Mean>=10 with a
  paired95% lower bound>0 vs production is a primary gate, not auto-deployment.
- Models still learn only play/pass; declarations/exchanges/collections use
  heuristics. Representative candidates omit some suit choices and out-of-turn
  bombs. Bigger networks do not remove these structural limitations.

The code uses local Unix sockets in a private temporary directory, bounded
messages and feature counts, dynamic1ms inference batching and actor limits1–12.
No cloud training, paid API, external model service or new app hosting.

## Run, checkpoint and recovery

```sh
uv sync --project research/torch --locked
research/torch/.venv/bin/python research/torch/train.py \
  --actors=12 --device=mps --deadline=UNIX_SECONDS \
  --out=/absolute/private/output --template=/absolute/small-model-template.json
```

Run in a frozen source copy; use the same command with `--resume` for recovery.
`--smoke` uses four warm-up rounds and two evaluation pairs and completes the
whole pipeline. The computer must remain powered on. The actual run has a
process-scoped caffeinate assertion; reboot/power loss is not prevented.

Every five minutes and on orderly termination, save both models, both Adam
states, replay, RNG, task cursor, pending jobs, evaluation progress and original
deadline. Two rotating slots and checksummed atomic pointers preserve the last
committed generation. Resume verifies source hashes, restores the original
budget and regenerates unfinished games. Asynchronous completion order is not
bitwise deterministic after a restart. If the final test has been opened,
resume refuses to repeat it; retain partial evaluation for review.

`status.json` reports actual teacher/student gradient counts, completed games,
losses, GPU allocations, actor PIDs and failures. `final-report.json` must have
complete=true before claiming results. The final `student-tfjs.json` exports
transposed dense weights to the existing JS format; smoke parity error was
1.49e-8 vs PyTorch CPU. This is a candidate artifact, not a shipped game model.

Raw inputs, checkpoints and credentials stay in ignored `.research-private/`.
The project manifest and uv lock are versioned; Python CI runs syntax, Ruff and
unit checks, and Dependabot checks uv daily. The updater is not active on GitHub
until these configurations are merged; no automatic production model release.

References: [PyTorch MPS](https://docs.pytorch.org/docs/2.15/notes/mps.html),
[TensorFlow.js backends](https://www.tensorflow.org/js/guide/platform_environment).
