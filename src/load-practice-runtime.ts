export type PracticeRuntime = typeof import('./practice-runtime');
let pending: Promise<PracticeRuntime> | undefined;

export function loadPracticeRuntime(): Promise<PracticeRuntime> {
  pending ??= import('./practice-runtime').catch((error: unknown) => {
    pending = undefined;
    throw error;
  });
  return pending;
}
