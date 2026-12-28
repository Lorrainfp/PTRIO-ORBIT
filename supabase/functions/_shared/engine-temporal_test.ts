import { assertEquals } from "jsr:@std/assert";
import { isEventAvailableAtCutoff } from "./engine-temporal.ts";

const cutoffDate = "2026-12-28";
const cutoffTime = "14:00";
const cutoffMs = Date.parse("2026-12-28T17:00:00.000Z");

Deno.test("aceita evento anterior confirmado antes do corte", () => {
  assertEquals(isEventAvailableAtCutoff({
    draw_date: "2026-12-27", draw_slot: "21:00:00",
    confirmed_at: "2026-12-28T10:00:00.000Z",
  }, cutoffDate, cutoffTime, cutoffMs), true);
});

Deno.test("aceita horário anterior no mesmo dia", () => {
  assertEquals(isEventAvailableAtCutoff({
    draw_date: cutoffDate, draw_slot: "13:59:00",
    confirmed_at: "2026-12-28T16:59:00.000Z",
  }, cutoffDate, cutoffTime, cutoffMs), true);
});

Deno.test("rejeita horário igual ao corte para evitar resultado ainda não publicado", () => {
  assertEquals(isEventAvailableAtCutoff({
    draw_date: cutoffDate, draw_slot: "14:00:00",
    confirmed_at: "2026-12-28T16:59:00.000Z",
  }, cutoffDate, cutoffTime, cutoffMs), false);
});

Deno.test("rejeita evento futuro mesmo se marcado confirmado", () => {
  assertEquals(isEventAvailableAtCutoff({
    draw_date: "2026-12-29", draw_slot: "09:00:00",
    confirmed_at: "2026-12-28T16:00:00.000Z",
  }, cutoffDate, cutoffTime, cutoffMs), false);
});

Deno.test("rejeita confirmação registrada depois do corte", () => {
  assertEquals(isEventAvailableAtCutoff({
    draw_date: "2026-12-27", draw_slot: "21:00:00",
    confirmed_at: "2026-12-28T18:00:00.000Z",
  }, cutoffDate, cutoffTime, cutoffMs), false);
});

Deno.test("rejeita evento sem timestamp de confirmação", () => {
  assertEquals(isEventAvailableAtCutoff({
    draw_date: "2026-12-27", draw_slot: "21:00:00",
    confirmed_at: null,
  }, cutoffDate, cutoffTime, cutoffMs), false);
});
