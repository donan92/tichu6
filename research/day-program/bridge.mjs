import { createInterface } from 'node:readline';
import { ActorPool } from './pool.mjs';

const pool = new ActorPool(Number(process.argv[2]));
const lines = createInterface({ input: process.stdin, crlfDelay: Infinity });
try {
  for await (const line of lines) {
    if (line.length > 1024 * 1024) throw Error('Oversized actor request');
    const request = JSON.parse(line);
    if (request.operation === 'close') break;
    const result = await pool.evaluate(request);
    process.stdout.write(JSON.stringify({ id: request.id, ...result }) + '\n');
  }
} finally {
  lines.close();
  await pool.close();
  process.stdin.destroy();
}
