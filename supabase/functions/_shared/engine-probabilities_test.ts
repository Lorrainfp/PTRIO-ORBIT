import { ENGINE_IDS } from "./engine-catalog.ts";
import { probabilityVector } from "./engine-probabilities.ts";

Deno.test("TODOS preserves independent event-presence probabilities", () => {
  const scores = Array.from({ length: 25 }, (_, i) => i === 0 ? 0.6 : i === 1 ? 0.4 : 0.2);
  for (const engine of [ENGINE_IDS[0], ENGINE_IDS[3], ENGINE_IDS[6]]) {
    const actual = probabilityVector(engine, scores, "TODOS");
    if (actual[0] !== 0.6 || actual[1] !== 0.4 || actual[2] !== 0.2) {
      throw new Error(engine + " must preserve per-group event-presence probabilities");
    }
    if (Math.abs(actual.reduce((sum, value) => sum + value, 0) - 5.8) > 1e-10) {
      throw new Error(engine + " must not be softmax-normalized as a mutually exclusive outcome");
    }
  }
});

Deno.test("non-probability TODOS scores are normalized only for ranking display", () => {
  const scores = Array.from({ length: 25 }, (_, i) => i - 12);
  const actual = probabilityVector(ENGINE_IDS[1], scores, "TODOS");
  const total = actual.reduce((sum, value) => sum + value, 0);
  if (Math.abs(total - 1) > 1e-10) throw new Error("Softmax ranking vector must sum to one");
});

Deno.test("uniform control keeps its declared 1/25 baseline", () => {
  const actual = probabilityVector(ENGINE_IDS[7], Array(25).fill(1 / 25), "TODOS");
  if (actual.some((value) => Math.abs(value - 1 / 25) > 1e-12)) {
    throw new Error("Uniform control must retain its uniform baseline");
  }
});
