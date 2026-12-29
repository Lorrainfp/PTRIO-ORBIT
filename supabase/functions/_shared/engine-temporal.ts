export type EventTemporalRecord = {
  draw_date: string;
  draw_slot: string;
  confirmed_at: string | null;
};

export function isEventAvailableAtCutoff(
  event: EventTemporalRecord,
  cutoffDate: string,
  cutoffTime: string,
  cutoffEpochMs: number,
): boolean {
  const slot = String(event.draw_slot).slice(0, 5);
  const drawIsPast =
    event.draw_date < cutoffDate ||
    (event.draw_date === cutoffDate && slot < cutoffTime);
  const confirmedAt = event.confirmed_at ? Date.parse(event.confirmed_at) : Number.NaN;
  const confirmationIsPast = Number.isFinite(confirmedAt) && confirmedAt <= cutoffEpochMs;
  return drawIsPast && confirmationIsPast;
}
