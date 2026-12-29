import { ENGINE_IDS } from "./engine-catalog.ts";

function softmax(scores: number[]): number[] {
  const finite = scores.map((value) => Number.isFinite(value) ? value : 0);
  const max = Math.max(...finite);
  const exponentials = finite.map((value) => Math.exp(Math.max(-60, Math.min(60, value - max))));
  const total = exponentials.reduce((sum, value) => sum + value, 0);
  return total ? exponentials.map((value) => value / total) : Array(25).fill(1 / 25);
}

function bounded(values: number[]): number[] {
  return values.map((value) => Number.isFinite(value) ? Math.max(0, Math.min(1, value)) : 0);
}

/**
 * Positional probability vectors are categorical and sum to one.
 * TODOS EVENT_PRESENCE_SCORE vectors are 25 independent Bernoulli
 * probabilities (a group may appear in any of five prize positions), so
 * they must not be transformed with softmax.
 */
export function probabilityVector(engine: string, scores: number[], target?: string): number[] {
  const probabilityEngines: string[] = [ENGINE_IDS[0], ENGINE_IDS[3], ENGINE_IDS[6], ENGINE_IDS[7]];
  const todosPresenceEngines: string[] = [ENGINE_IDS[0], ENGINE_IDS[3], ENGINE_IDS[6]];
  if (target === "TODOS" && todosPresenceEngines.includes(engine)) {
    return bounded(scores);
  }
  return probabilityEngines.includes(engine) ? bounded(scores) : softmax(scores);
}
