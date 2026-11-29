import test from 'node:test';
import assert from 'node:assert/strict';
import { verifyServerVersion } from '../scripts/check-deployed-version.mjs';

const expected = {
  appVersion: 'test-version',
  botPolicyVersion: 'test-policy',
};
const healthy = { ok: true, version: 6, ...expected };
const response = (value) =>
  Response.json(value, { headers: { 'Cache-Control': 'no-store' } });

test('release check reads only uncached public health and requires both exact identities', async () => {
  const result = await verifyServerVersion(
    'https://example.test',
    expected,
    async (url, options) => {
      assert.equal(String(url), 'https://example.test/health');
      assert.equal(options.method, 'GET');
      assert.equal(options.cache, 'no-store');
      assert.ok(options.signal instanceof AbortSignal);
      return response(healthy);
    },
  );
  assert.deepEqual(result, {
    endpoint: 'https://example.test/health',
    ...expected,
    protocolVersion: 6,
    passed: true,
  });
  for (const changed of [
    { ...healthy, appVersion: 'old' },
    { ...healthy, botPolicyVersion: 'old' },
    { ...healthy, version: 5 },
    { ok: true, version: 6 },
    { ...healthy, ok: false },
  ])
    await assert.rejects(() =>
      verifyServerVersion('https://example.test', expected, async () =>
        response(changed),
      ),
    );
  await assert.rejects(
    () =>
      verifyServerVersion('https://example.test', expected, async () =>
        Response.json(healthy),
      ),
    /cached/,
  );
  await assert.rejects(
    () =>
      verifyServerVersion(
        'https://example.test',
        expected,
        async () => new Response('', { status: 503 }),
      ),
    /request failed/,
  );
});

test('release checks reject credential-bearing or non-origin URLs before fetching', async () => {
  for (const base of [
    'https://user:secret@example.test',
    'https://example.test/?token=secret',
    'https://example.test/#secret',
    'https://example.test/room',
    'file:///tmp/x',
  ])
    await assert.rejects(() =>
      verifyServerVersion(base, expected, () => assert.fail('must not fetch')),
    );
});
