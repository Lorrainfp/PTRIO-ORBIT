import { ENGINE_COUNT, ENGINE_IDS, SYNTHETIC_REFERENCE_LAYER } from "./engine-catalog.ts";

Deno.test("contrato possui oito motores únicos", () => {
  if (ENGINE_IDS.length !== ENGINE_COUNT) throw new Error("Expected exactly eight engines");
  if (new Set(ENGINE_IDS).size !== ENGINE_COUNT) throw new Error("Engine IDs must be unique");
});

Deno.test("validação preditiva e controle uniforme são motores; sintético é transversal", () => {
  if (!ENGINE_IDS.includes("predictive_validation_v1")) throw new Error("Predictive validation engine missing");
  if (!ENGINE_IDS.includes("uniform_control_v1")) throw new Error("Uniform control engine missing");
  if ((ENGINE_IDS as readonly string[]).includes(SYNTHETIC_REFERENCE_LAYER)) {
    throw new Error("Synthetic reference layer must not be counted as a forecast engine");
  }
});
