// Synthetic training contexts, never a production declaration policy.
export const CALL_SCENARIOS = [
  'none',
  'self-small',
  'partner-small',
  'self-large',
  'partner-large',
  'opponent-small',
  'opponent-large',
];
export function callScenario(seed, modelTeam = null) {
  if (
    !Number.isSafeInteger(seed) ||
    seed < 0 ||
    ![null, 0, 1].includes(modelTeam)
  )
    throw Error('Invalid call scenario seed/team');
  const name = CALL_SCENARIOS[seed % CALL_SCENARIOS.length];
  if (name === 'none') return { name };
  const own = modelTeam ?? seed % 2;
  const caller = name.startsWith('self')
    ? own
    : name.startsWith('partner')
      ? own + 4
      : 1 - own;
  return { name, caller, points: name.endsWith('large') ? 200 : 100 };
}
export function scenarioDeclaration(state, seat, scenario) {
  if (!scenario || scenario.name === 'none') return null;
  if (
    !CALL_SCENARIOS.includes(scenario.name) ||
    !Number.isInteger(scenario.caller) ||
    scenario.caller < 0 ||
    scenario.caller > 5 ||
    ![100, 200].includes(scenario.points)
  )
    throw Error('Invalid call scenario');
  if (seat !== scenario.caller) return null;
  // Large calls see the initial ten only. Small targets skip Large so they can
  // declare Small legally just before their first actual play, not after it.
  if (state.phase === 'grand')
    return { type: 'grand', call: scenario.points === 200 };
  if (
    state.phase === 'play' &&
    scenario.points === 100 &&
    !state.calls[seat] &&
    !state.played[seat]
  )
    return { type: 'tichu' };
  return null;
}
export function callRole(state, seat) {
  if (state.calls[seat]) return 'self';
  if ([2, 4].some((offset) => state.calls[(seat + offset) % 6]))
    return 'partner';
  if ([1, 3, 5].some((offset) => state.calls[(seat + offset) % 6]))
    return 'opponent';
  return 'none';
}
