-- Run in Supabase SQL Editor as project owner before enabling USER_USAGE_ENABLED.
-- No access from browser clients, even if they have an authenticated Supabase JWT.
begin;
create table if not exists public.hanav_user_usage (
    day date not null,
    session_id uuid not null,
    email text not null check (length(email) between 3 and 254),
    first_seen timestamptz not null,
    last_seen timestamptz not null,
    primary key (day, session_id),
    check (last_seen >= first_seen)
);
alter table public.hanav_user_usage enable row level security;
revoke all on table public.hanav_user_usage from public, anon, authenticated;
grant select, insert, update, delete on table public.hanav_user_usage to service_role;
create index if not exists hanav_user_usage_day_email_idx on public.hanav_user_usage(day, email);
commit;

-- Required to enforce 30-day retention even when the application is unused.
-- Enable the pg_cron extension in Supabase Dashboard (Integrations > Cron)
-- before running the following statement if it is not already installed.
select cron.schedule('hanav-usage-retention', '5 15 * * *',
  $delete from public.hanav_user_usage
    where day < (now() at time zone 'Asia/Seoul')::date - 29$);
