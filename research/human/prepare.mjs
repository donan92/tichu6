import { readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { humanExamples } from './dataset.mjs';
const [input, output] = process.argv.slice(2);
if (!input || !output)
  throw Error('Usage: prepare.mjs private-export.json private-examples.json');
const raw = await readFile(input);
const data = humanExamples(JSON.parse(raw));
data.sourceHash = createHash('sha256').update(raw).digest('hex');
await writeFile(output, JSON.stringify(data), { mode: 0o600, flag: 'wx' });
console.log(
  JSON.stringify({ ...data.stats, trainableChoices: data.examples.length }),
);
