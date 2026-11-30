# Offline six-player scorekeeper

Open **Utilities → Offline Tichu scorekeeper** from the home screen, before
joining a room. No nickname, game connection or server write is required.
The page must first be loaded from the website; this feature does not install a
service worker or guarantee a fresh browser launch without internet.

Create a game with a title, two team names and a target score (default 1,000).
For each round, enter card points **after** fifth/sixth-place settlement; this is
not an automatic captured-card or finishing-order calculator. Card points sum to
200, in multiples of five, and may range from -25 to225 because of the Phoenix.
A triple victory replaces card points with300:0. Add each caller's name, team,
Small/Large and success/failure. Only the first finisher personally succeeds;
other callers lose their declared points, including during a triple victory.

Each row can be edited, and all later cumulative totals are recomputed. Settings
change team names/target without changing rounds. Deleting a game and leaving an
unfinished editor both require explicit confirmation. Scores are stored only in
this browser's localStorage under `tichu6.offline-scores.v1`, with20 games and200
rounds per game maximum. Clearing site data deletes them. Unreadable saved data
is not overwritten. A failed save keeps the editor open and displays an error.
There is no account sync, export, concurrent-tab merge or server backup.

Implementation: `src/offline-score.ts` owns validation/scoring/loading;
`src/views/UtilitiesView.vue` owns the local UI and persistence. The view is
lazy-loaded from App, independently of online session state. All copy is in the
English/Korean language packs. Game rules/server/storage schemas are unchanged.
