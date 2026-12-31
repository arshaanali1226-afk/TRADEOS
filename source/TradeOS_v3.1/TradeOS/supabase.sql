-- Optional private snapshot archive. Execute only in a separate approved project.
create table if not exists public.tradeos_snapshots(
 id text primary key, created_at timestamptz default now(), payload jsonb not null
);
alter table public.tradeos_snapshots enable row level security;
revoke all on public.tradeos_snapshots from anon,authenticated;
grant insert,select on public.tradeos_snapshots to service_role;
