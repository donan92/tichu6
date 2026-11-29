# Contributing

Read `AGENTS.md` and `docs/STATUS.md` first. The interface supports English and Korean; code identifiers use English.

## Setup

Use Node.js 22.18 or newer (CI uses Node.js 26), Git, and npm. Install development tools with `npm ci` when a lockfile is present. No Cloudflare credential is required for unit tests or the local Worker.

```sh
npm test
npm run check
npm run format:check
npm run build
npm run dev:server
npm run dev
```

`format:check` checks tracked and unignored new source files through Git's file
inventory. It avoids traversing private self-play datasets and still respects
Prettier's ignore rules. Deleted files and local environments are excluded.

The static preview runs on port 5173; Wrangler uses 8787. See README for selecting the local API. Never test capacity limits against the public service while people may be playing.

## Changes and pull requests

- Use trunk-based development with `main` as the shared integration branch. Keep commits focused and integrate validated checkpoints into `main`; avoid long-lived feature/research branches. Use a temporary isolated worktree for conflicts or concurrent work and return to `main` after integration.
- For a checkpoint without a production release, use the existing `[CF-Pages-Skip]` commit marker. Never treat a saved checkpoint as a verified deployment.
- Describe the user-visible problem and behavior, meaningful verification, and any migration or compatibility impact.
- Cover server authorization and malformed requests when changing the protocol. Cover hidden-card privacy when changing snapshots.
- Keep existing game-rule tests green; rule changes need an explicit product decision.
- Update README and the architecture/security docs when behavior changes. Update `docs/STATUS.md` for unfinished handoffs with exact next steps.
- Do not commit `.wrangler/`, `node_modules/`, credentials, access tokens, private game dumps, or real participant identifiers.

## Release

A maintainer deploys the backend with `npm run deploy:server` using their own Cloudflare login. Pushing approved changes to `main` triggers Pages. Check both deployment results and run a small production smoke test. Do not infer a live release from local tests. Paid upgrades and access expansion need explicit owner approval.

After backend deployment, run `node scripts/check-deployed-version.mjs https://<worker-host>`.
This read-only check requires an uncached `/health` response whose `appVersion`
matches `package.json` and whose `botPolicyVersion` matches the shared application
policy. The existing numeric `version: 6` is the transport protocol, not a release
number. Health reads no room storage or operator secret. It identifies the Worker
build's configured policy; it does not prove live game execution, frontend rollout,
strength or capacity. Still confirm Pages and the owned-room bot/reconnect smoke.

## Reporting issues

Include the visible version, browser, the action that failed, expected/actual behavior, and reproduction steps. Redact room/session credentials and private cards. Send security reports privately to the repository owner; do not publish exploitable details or secrets in a public issue.

## Dependency maintenance

- Keep JavaScript and Python libraries on the latest stable releases, including major versions. Do not use prereleases or floating CDN/latest URLs in production.
- Dependabot checks npm and GitHub Actions daily and opens update PRs. Commit manifest and lockfile updates together; require tests, syntax checks, build, and applicable Worker integration checks before merging. Failed upgrades must be repaired, not silently ignored or pinned indefinitely.
- Python performance-analysis dependencies are managed in `scripts/performance/pyproject.toml` and `uv.lock`. Update both together; CI checks Ruff, syntax and graph generation, and Dependabot checks uv daily. Keep virtual environments and raw heaps out of Git.
- Python training uses `research/torch/pyproject.toml` and `uv.lock`, a dedicated Python CI job and daily uv Dependabot checks. Run `uv sync --project research/torch --locked`, Ruff and pytest as documented in `research/torch/README.md`. Keep manifests and locks together; do not commit environments, checkpoints or private records.
- Automated update PRs are not automatic production releases. Do not claim updates are active until the configuration is on the default branch.

## Languages

Use i18next semantic keys, e.g. `lounge.createRoom` or `error.invalidNickname`. Add matching text and named interpolation variables to `src/locales/en.json` and `src/locales/ko.json`. Do not use sentences as keys or concatenate translated sentence fragments. For a new language, add its JSON file and native label to `src/locales/index.js`; the selector and supported-language list derive from that registry.

`npm test` verifies locale key/variable parity, plurals, regional fallback, language-neutral game records, and error privacy. Keep translations as plain text. Vue text interpolation escapes translated output, including toast messages; never use `v-html`. Dependencies are bundled locally with Vite, without a runtime CDN.

## Frontend architecture

- `src/main.ts` mounts Vue, Pinia, and i18next-vue. Views and components use `<script setup lang="ts">`.
- `src/stores/session.ts` owns room membership, connection state, selected cards, and practice scheduling. Keep the WebSocket and raw practice engine state out of deep reactive proxies.
- `src/server-room.ts` owns transport, bounded initial retries, heartbeat, and private local credentials. Preserve the v4 storage key so existing players can reconnect.
- `src/types.ts` defines protocol and game view contracts. Shared `src/game.js` remains the authoritative engine, with a declaration boundary for the TypeScript frontend. Active server modules use strict TypeScript, checked separately against Wrangler-generated runtime types. The shared engine and preserved legacy GameRoom implementation remain JavaScript and are regression-tested, not TypeScript-checked.
- `npm run lint:fix` fixes lint issues; `npm run format` applies Prettier. CI requires zero lint warnings, strict type checks, formatting, unit/component tests, a build, an audit, and local Worker integration.
- JavaScript uses ES2026 via Vite/Oxc. The stable TypeScript 7.0.2 server compiler and TypeScript 6.0.3 Vue API support named targets only through ES2025, so no-emit checking uses ESNext. ESNext is not a fixed synonym for ES2026; Vite controls output. Do not introduce unsupported browser APIs solely because types exist.
- Orval is not used: gameplay uses WebSocket messages, not an OpenAPI HTTP contract. Reconsider if a substantive HTTP API is added.
- Server type checking uses stable TypeScript 7 through the `typescript-compiler` npm alias. Vue/ESLint need the TypeScript 6 API, provided by Microsoft's maintained `@typescript/typescript6` compatibility package aliased as `typescript`; its current API dependency is 6.0.3. This follows the [official side-by-side migration](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/). The compiler alias avoids ESLint's optional `@typescript/native` API peer, which currently requires a prerelease. `typecheck:server` invokes the native package path explicitly because npm may link bare `tsc` to the compatibility compiler. Keep both aliases on stable releases, without `--force` or `--legacy-peer-deps`, and verify `npm ci` plus actual compiler versions when upgrading.
- The js-beautify subdependency overrides update its vulnerable glob/editorconfig versions. Keep them until upstream adopts fixed releases; validate upgrades with component tests and npm audit.
- Environment files and Worker `.dev.vars` are ignored. Never place secrets in `VITE_*` variables: Vite exposes those to the browser. Account IDs and the public Worker URL are identifiers, not authentication secrets.

## Version and patch-note checklist

For **every version change**, bump `package.json` and the two root version fields
in `package-lock.json`, then prepend `{ "version": "x.y.z", "summary": "patches.semanticKey" }`
to `src/release-notes.json`. Add that key to all registered language packs. Keep old
entries; the modal displays only the newest five, one short sentence per version.

Write for players: new actions, visible improvements, or meaningful fixes. Use
`버그 수정` / `Bug fixes.` for routine changes with no useful player-facing detail.
Avoid technical release logs. The initial history groups patches by their actual
published version; it does not assign new version numbers to older deployments.

`npm run release:check` rejects missing current-version notes, duplicate or
misordered versions, inconsistent lockfile versions, missing translations, and
multiline/overlong summaries. It runs automatically in `npm run check` (and CI),
before `npm run build` (Pages), and before `npm run deploy:server`. Update the note
before running those commands; do not bypass the hooks. This validates completeness,
not editorial accuracy, so review the one-line summary before merging.

## Server architecture

Application bot decisions use `src/bot-policy.ts`: its immutable version/action pair
is shared by isolated room execution, local fallback, practice and deadline
takeover. Keep `allowDeclarations: false` for forced human actions. The engine
bot remains the incumbent research reference; do not change that baseline merely
to switch an application model. A model release must verify all execution paths,
permission-sensitive decision caches and actual local Worker behavior.

`src/create-neural-bot.ts` prepares an immutable policy from a reviewed bundled
network. It shares the exact portable JavaScript inference implementation used
by evaluation, through `research/day-program/neural-policy.d.ts`; the declaration
file does not TypeScript-check that JavaScript implementation. The factory is
not an activation switch or a transport API. Keep model configuration bundled,
preserve declaration permissions, and rerun exact selected-artifact/application
preflight before changing `src/bot-policy.ts` to use it.

- `server/worker.ts` uses Hono for HTTP routing, origin checks and connection limits. Durable Object WebSocket upgrades bypass response wrapping; Hono does not own gameplay sockets.
- `server/lounge.ts` wires services and owns the concurrency gate, persist-before-ack ordering, hibernation and alarm callbacks. Never move an acknowledgement ahead of a successful repository save.
- `session/` handles token authentication and identity reconnects; `room/` handles membership and public snapshots; `game/` invokes the shared engine; `lifecycle/` handles idle takeover and expiry; `persistence/` owns the unchanged `lounge` storage key. Dependencies are explicit constructor arguments.
- `transport/protocol.ts` validates unknown JSON before services use it. TypeScript types do not replace runtime validation or authenticated socket identity. Public snapshots use an explicit allowlist.
- `tsconfig.server.json` is strict and separate from browser DOM types. `npm run typecheck` includes both frontend and server, and `predeploy:server` runs the server check. Wrangler generates ignored `worker-configuration.d.ts` from the current configuration; do not edit it.
- Node 22.18+ executes erasable TypeScript imports in unit tests; do not use enums, parameter properties, or runtime decorators in these modules. Keep fixtures pointed at the real TypeScript entrypoint. Run local Worker transport and idle suites after server changes.
- The legacy `GameRoom` binding/class and its JavaScript module are retained for stored objects; the public router never creates new legacy rooms. Do not remove the binding or delete stored rooms as part of refactoring.
