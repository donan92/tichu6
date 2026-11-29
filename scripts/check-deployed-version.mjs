import assert from 'node:assert/strict';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import packageInfo from '../package.json' with { type: 'json' };
import { botPolicy } from '../src/bot-policy.ts';

/** Read-only build/policy identity check; not evidence of live game behavior. */
export async function verifyServerVersion(
  base,
  expected = {
    appVersion: packageInfo.version,
    botPolicyVersion: botPolicy.version,
  },
  fetcher = fetch,
) {
  const endpoint = new URL(base);
  assert.ok(
    ['http:', 'https:'].includes(endpoint.protocol) &&
      !endpoint.username &&
      !endpoint.password &&
      !endpoint.search &&
      !endpoint.hash &&
      endpoint.pathname === '/',
    'Provide a server origin without credentials, path, query or fragment',
  );
  endpoint.pathname = '/health';
  const response = await fetcher(endpoint, {
    method: 'GET',
    cache: 'no-store',
    signal: AbortSignal.timeout(15000),
  });
  assert.equal(response.status, 200, 'Server health request failed');
  assert.ok(
    response.headers
      .get('Cache-Control')
      ?.split(',')
      .some((value) => value.trim() === 'no-store'),
    'Health response must not be cached',
  );
  const value = await response.json();
  assert.equal(value.ok, true, 'Server is not healthy');
  assert.equal(value.version, 6, 'Unexpected transport protocol');
  assert.equal(
    value.appVersion,
    expected.appVersion,
    'Deployed application version differs',
  );
  assert.equal(
    value.botPolicyVersion,
    expected.botPolicyVersion,
    'Deployed bot policy differs',
  );
  return {
    endpoint: endpoint.toString(),
    appVersion: value.appVersion,
    botPolicyVersion: value.botPolicyVersion,
    protocolVersion: value.version,
    passed: true,
  };
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(resolve(process.argv[1])).href
) {
  assert.equal(
    process.argv.length,
    3,
    'Usage: node scripts/check-deployed-version.mjs <server-origin>',
  );
  console.log(JSON.stringify(await verifyServerVersion(process.argv[2])));
}
