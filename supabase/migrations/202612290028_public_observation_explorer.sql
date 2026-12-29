-- Public, read-only exploration of parsed evidence without exposing raw HTML bodies.
-- Candidate observations remain separate from the curated official-results view.
create or replace view public.orbit_observation_explorer as
select
  o.id as observation_id,
  o.universe,
  o.draw_date,
  o.draw_slot,
  o.position,
  o.milhar,
  o.animal_group,
  o.parser_version,
  o.observed_at,
  s.code as source_code,
  s.label as source_label,
  c.id as raw_capture_id,
  c.requested_url,
  c.captured_at,
  c.content_sha256,
  c.byte_length,
  c.http_status,
  c.capture_status,
  coalesce(e.status,'PENDING_RECONCILIATION') as event_status,
  q.reason_code as quarantine_reason
from public.orbit_source_observations o
join public.orbit_sources s on s.id=o.source_id
join public.orbit_raw_captures c on c.id=o.raw_capture_id
left join public.orbit_draw_events e
  on e.universe=o.universe and e.draw_date=o.draw_date and e.draw_slot=o.draw_slot
left join lateral (
  select q0.reason_code
  from public.orbit_quarantine q0
  where q0.source_observation_id=o.id or
        (q0.raw_capture_id=o.raw_capture_id and q0.draw_date=o.draw_date
         and q0.draw_slot=o.draw_slot and q0.position=o.position)
  order by q0.created_at desc
  limit 1
) q on true;

grant select on public.orbit_observation_explorer to anon,authenticated;
