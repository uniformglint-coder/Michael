create extension if not exists vector with schema extensions;

create table if not exists public.michael_conversations (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null default 'New conversation',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists michael_conversations_owner_updated_idx on public.michael_conversations(user_id, updated_at desc);

create table if not exists public.michael_messages (
  id uuid primary key default gen_random_uuid(),
  conversation_id uuid not null references public.michael_conversations(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  role text not null check (role in ('user','assistant')),
  content text not null,
  created_at timestamptz not null default now()
);
create index if not exists michael_messages_conversation_created_idx on public.michael_messages(conversation_id, created_at);

create table if not exists public.michael_memories (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  content text not null,
  embedding extensions.vector(1536),
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create index if not exists michael_memories_owner_created_idx on public.michael_memories(user_id, created_at desc);

alter table public.michael_conversations enable row level security;
alter table public.michael_messages enable row level security;
alter table public.michael_memories enable row level security;

drop policy if exists michael_conversations_owner_all on public.michael_conversations;
create policy michael_conversations_owner_all on public.michael_conversations for all to authenticated
using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
drop policy if exists michael_messages_owner_all on public.michael_messages;
create policy michael_messages_owner_all on public.michael_messages for all to authenticated
using ((select auth.uid()) = user_id)
with check ((select auth.uid()) = user_id and exists (
  select 1 from public.michael_conversations c where c.id = conversation_id and c.user_id = (select auth.uid())
));
drop policy if exists michael_memories_owner_all on public.michael_memories;
create policy michael_memories_owner_all on public.michael_memories for all to authenticated
using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);

grant select, insert, update, delete on public.michael_conversations to authenticated;
grant select, insert, update, delete on public.michael_messages to authenticated;
grant select, insert, update, delete on public.michael_memories to authenticated;

create table if not exists public.michael_jobs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  kind text not null,
  payload jsonb not null default '{}'::jsonb,
  result jsonb not null default '{}'::jsonb,
  status text not null default 'queued' check (status in ('queued','running','succeeded','failed','dead')),
  attempts integer not null default 0,
  max_attempts integer not null default 5,
  available_at timestamptz not null default now(),
  locked_at timestamptz,
  last_error text,
  idempotency_key text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists michael_jobs_ready_idx on public.michael_jobs(status, available_at) where status = 'queued';
alter table public.michael_jobs enable row level security;
drop policy if exists michael_jobs_owner_read on public.michael_jobs;
create policy michael_jobs_owner_read on public.michael_jobs for select to authenticated using ((select auth.uid()) = user_id);
drop policy if exists michael_jobs_owner_insert on public.michael_jobs;
create policy michael_jobs_owner_insert on public.michael_jobs for insert to authenticated with check ((select auth.uid()) = user_id);
grant select, insert on public.michael_jobs to authenticated;

create or replace function public.michael_match_memories(
  query_embedding extensions.vector(1536),
  match_count integer default 5
)
returns table (id uuid, content text, metadata jsonb, similarity double precision)
language sql stable security invoker set search_path = ''
as $$
  select m.id, m.content, m.metadata,
         1 - (m.embedding operator(extensions.<=>) query_embedding) as similarity
  from public.michael_memories m
  where m.user_id = (select auth.uid()) and m.embedding is not null
  order by m.embedding operator(extensions.<=>) query_embedding
  limit greatest(1, least(match_count, 10));
$$;
grant execute on function public.michael_match_memories(extensions.vector, integer) to authenticated;

create unique index if not exists michael_jobs_user_idempotency_key_uidx on public.michael_jobs(user_id, idempotency_key) where idempotency_key is not null;
