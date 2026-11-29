// Opt-in evaluation adapter; the unchanged structure runner owns game semantics.
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { playStructureRound, runStructureActor } from './structure-actor.mjs';
import { appendStructure } from './structure-feature.mjs';
import { appendBomb } from './bomb-feature.mjs';

const augment = (rows) => appendBomb(appendStructure(rows));

export function playBombRound(task, predict) {
  return playStructureRound(task, predict, augment);
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(resolve(process.argv[1])).href
)
  await runStructureActor(playBombRound);
