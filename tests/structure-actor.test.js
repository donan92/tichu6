import test from 'node:test';
import assert from 'node:assert/strict';
import net from 'node:net';
import { spawn } from 'node:child_process';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { playStructureRound } from '../research/torch/structure-actor.mjs';
import { structureValue } from '../research/torch/structure-feature.mjs';

const task = {
  id: 0,
  kind: 'evaluation',
  model: 'dummy-zero-control',
  modelTeam: 0,
  modelSeats: 3,
  opponent: 'baseline',
  namespace: 'structure-actor-regression',
  seed: 1,
  callScenarios: true,
  behaviorMetrics: true,
};
const resultFields = ({
  delta,
  moves,
  agreement,
  behavior,
  firstOut,
  callCoverage,
  callScenario,
  callOutcomes,
}) => ({
  delta,
  moves,
  agreement,
  behavior,
  firstOut,
  callCoverage,
  callScenario,
  callOutcomes,
});

test('evaluation actor adds aligned structure values while base-only policy stays deterministic', async () => {
  let calls = 0;
  const predict = async ({ rows, model }) => {
    assert.equal(model, task.model);
    const buffer = Buffer.from(rows, 'base64');
    assert.equal(buffer.length % (222 * 4), 0);
    const values = new Float32Array(
      buffer.buffer,
      buffer.byteOffset,
      buffer.byteLength / 4,
    );
    const scores = [];
    for (let offset = 0; offset < values.length; offset += 222) {
      const base = Array.from(values.subarray(offset, offset + 221));
      assert.ok(Math.abs(values[offset + 221] - structureValue(base)) < 1e-7);
      // Frozen-style base policy deliberately ignores the appended scalar.
      scores.push(-base.slice(52, 104).reduce((sum, count) => sum + count, 0));
    }
    calls++;
    return { index: scores.indexOf(Math.max(...scores)) };
  };
  const first = await playStructureRound(task, predict);
  const second = await playStructureRound(task, predict);
  assert.deepEqual(resultFields(first), resultFields(second));
  assert.equal(first.rows, null);
  assert.deepEqual(first.targets, []);
  assert.ok(calls > 0 && first.timings.predictionCalls > 0);
  assert.equal(first.callScenario, 'self-small');
});

test('teacher reference is explicit, local and uses the same evaluation result contract', async () => {
  const result = await playStructureRound(
    { ...task, teacherReference: true },
    () => {
      throw Error('Teacher reference must not request neural inference');
    },
  );
  assert.equal(result.timings.predictionCalls, 0);
  assert.equal(result.agreement.same, result.agreement.total);
  assert.ok(result.behavior.decisions > 0);
  assert.equal(result.rows, null);
  assert.deepEqual(result.targets, []);
});

test('training tasks and malformed teacher-reference flags are rejected', async () => {
  for (const changes of [
    { kind: 'train' },
    { kind: 'warm' },
    { teacherReference: 'yes' },
    { modelSeats: 4 },
  ])
    await assert.rejects(
      playStructureRound({ ...task, ...changes }, () => {}),
      /evaluation task/,
    );
});

test('zero-feature base policy preserves the original actor game trajectory', async () => {
  const directory = await mkdtemp(join(tmpdir(), 't6-structure-actor-'));
  const socketPath = join(directory, 'actor.sock');
  let assigned = false,
    record,
    child,
    socket,
    timer;
  const choose = (encoded, width) => {
    const buffer = Buffer.from(encoded, 'base64');
    assert.equal(buffer.length % (width * 4), 0);
    const values = new Float32Array(
      buffer.buffer,
      buffer.byteOffset,
      buffer.byteLength / 4,
    );
    const scores = [];
    for (let offset = 0; offset < values.length; offset += width)
      scores.push(
        -Array.from(values.subarray(offset + 52, offset + 104)).reduce(
          (a, b) => a + b,
          0,
        ),
      );
    return { index: scores.indexOf(Math.max(...scores)) };
  };
  let rejectRun;
  const failure = new Promise((_, reject) => {
    rejectRun = reject;
  });
  const server = net.createServer((connection) => {
    socket = connection;
    let buffered = '';
    connection.on('data', (data) => {
      buffered += data.toString();
      try {
        for (;;) {
          const end = buffered.indexOf('\n');
          if (end < 0) break;
          const message = JSON.parse(buffered.slice(0, end));
          buffered = buffered.slice(end + 1);
          let reply;
          if (message.type === 'task') {
            reply = assigned ? { stop: true } : task;
            assigned = true;
          } else if (message.type === 'predict')
            reply = choose(message.rows, 221);
          else if (message.type === 'result') {
            record = message;
            reply = { ok: true };
          } else throw Error('Unexpected legacy actor request');
          connection.write(JSON.stringify(reply) + '\n');
        }
      } catch (error) {
        rejectRun(error);
        connection.destroy();
      }
    });
    connection.on('error', rejectRun);
  });
  try {
    await new Promise((resolve, reject) => {
      server.once('error', reject);
      server.listen(socketPath, resolve);
    });
    child = spawn(
      process.execPath,
      ['research/torch/actor.mjs', socketPath, '0'],
      { stdio: ['ignore', 'ignore', 'pipe'] },
    );
    let stderr = '';
    child.stderr.on('data', (data) => {
      stderr += data.toString();
    });
    const exited = new Promise((resolve, reject) => {
      child.once('error', reject);
      child.once('exit', (code) =>
        code === 0 ? resolve() : reject(Error(stderr)),
      );
    });
    timer = setTimeout(
      () => rejectRun(Error('Legacy actor timed out')),
      10_000,
    );
    await Promise.race([exited, failure]);
    assert.ok(record);
    const enhanced = await playStructureRound(task, async ({ rows }) =>
      choose(rows, 222),
    );
    assert.deepEqual(resultFields(enhanced), resultFields(record));
  } finally {
    clearTimeout(timer);
    if (child && child.exitCode === null) child.kill();
    socket?.destroy();
    await new Promise((resolve) => server.close(resolve));
    await rm(directory, { recursive: true, force: true });
  }
});
