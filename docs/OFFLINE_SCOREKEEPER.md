# Offline six-player scorekeeper

Open **Utilities → Offline Tichu scorekeeper** from the home screen, before
joining a room. No nickname, game connection or server write is required.
The page must first be loaded from the website; this feature does not install a
service worker or guarantee a fresh browser launch without internet.

Create a game with a title, two team names and a target score (default 1,000).
The home entry uses the shared collapsible guide style. New nickname fields default
to john, while saved names remain unchanged. Declaration names default to john,
john2, etc., and remain editable.

For each round, enter the left team’s card points **after** fifth/sixth-place settlement; this is
not an automatic captured-card or finishing-order calculator. Card points sum to
200 (the right team is filled automatically), in multiples of five, and may range from -25 to225 because of the Phoenix.
A triple victory replaces card points with300:0. Add each caller's name, team,
Small/Large and success/failure. Only the first finisher personally succeeds;
other callers lose their declared points, including during a triple victory.

Each row can be edited, and all later cumulative totals are recomputed. Settings
change team names/target without changing rounds. Deleting a game and leaving an
unfinished editor both require explicit confirmation. Scores are stored only in
this browser's localStorage under `tichu6.offline-scores.v1`, with at most 30 games and 200
rounds per game. Games expire seven days after creation; edits do not extend
retention. Older games are removed first when the cap is exceeded. Legacy
records without timestamps receive their first migration time as creation time.
Cleanup runs on load/save and every 30 seconds while the calculator is open;
closed browsers are cleaned on their next calculator visit. Clearing site data deletes them. Unreadable saved data
is not overwritten. A failed save keeps the editor open and displays an error.
There is no account sync, export, concurrent-tab merge or server backup.

Implementation: `src/offline-score.ts` owns validation/scoring/loading;
`src/views/UtilitiesView.vue` owns the local UI and persistence. The view is
lazy-loaded from App, independently of online session state. All copy is in the
English/Korean language packs. Game rules/server/storage schemas are unchanged.

Card entry requests a numeric mobile keypad. Typing is left untouched until blur,
Enter or submission, then rounded to the nearest five and clamped to -25..225.
A separate ± control supports negative points on keypads without a minus key.
Empty input stays empty and cannot save. The other team remains read-only.
