import { writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { botPolicySpecification } from '../../src/bot-policy.ts';
import { decodePackedNetwork } from '../../src/bot-network.ts';
const out = resolve(process.argv[2]);
const { packed, parameters, threshold, version } = botPolicySpecification;
writeFileSync(
  resolve(out, 'parent.json'),
  JSON.stringify(decodePackedNetwork(packed)),
  { flag: 'wx' },
);
writeFileSync(
  resolve(out, 'reference.json'),
  JSON.stringify({ parameters, threshold, version }),
  { flag: 'wx' },
);
