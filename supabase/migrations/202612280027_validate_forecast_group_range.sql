-- Tighten the new-forecast group contract without rewriting historical migrations.
-- TODOS requires exactly two distinct groups, both within the supported 1..25 range.
-- Positional targets G1..G5 require exactly one valid group.
create or replace function public.orbit_validate_new_forecast_pick()
returns trigger language plpgsql as $$
begin
  if new.selected_group is not null then
    if new.target='TODOS' then
      if coalesce(cardinality(new.selected_groups),0) <> 2
         or new.selected_groups[1] is null
         or new.selected_groups[2] is null
         or new.selected_groups[1] not between 1 and 25
         or new.selected_groups[2] not between 1 and 25
         or new.selected_groups[1] is distinct from new.selected_group
         or new.selected_groups[2] is not distinct from new.selected_groups[1] then
        raise exception 'TODOS selected_groups must contain two distinct groups in 1..25, with selected_group first';
      end if;
    elsif coalesce(cardinality(new.selected_groups),0) <> 1
       or new.selected_groups[1] is null
       or new.selected_groups[1] not between 1 and 25
       or new.selected_group not between 1 and 25
       or new.selected_groups[1] is distinct from new.selected_group then
      raise exception 'selected_groups must contain exactly selected_group in 1..25';
    end if;
  end if;
  return new;
end;
$$;
