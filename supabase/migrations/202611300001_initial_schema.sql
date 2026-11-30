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
