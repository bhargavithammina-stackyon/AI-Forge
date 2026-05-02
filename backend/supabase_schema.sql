create extension if not exists "pgcrypto";

create table if not exists profiles (
    id uuid primary key references auth.users(id) on delete cascade,
    email text not null unique,
    full_name text,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists chat_threads (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references profiles(id) on delete cascade,
    title text not null default 'New Chat',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists chat_messages (
    id uuid primary key default gen_random_uuid(),
    thread_id uuid not null references chat_threads(id) on delete cascade,
    role text not null check (role in ('user', 'assistant')),
    content text not null,
    created_at timestamptz not null default now()
);

create index if not exists idx_chat_threads_user_id_updated_at on chat_threads(user_id, updated_at desc);
create index if not exists idx_chat_messages_thread_id_created_at on chat_messages(thread_id, created_at asc);

create or replace function update_timestamp_column()
returns trigger as $$
begin
    new.updated_at = now();
    return new;
end;
$$ language plpgsql;

drop trigger if exists trg_profiles_updated_at on profiles;
create trigger trg_profiles_updated_at
before update on profiles
for each row
execute procedure update_timestamp_column();

drop trigger if exists trg_chat_threads_updated_at on chat_threads;
create trigger trg_chat_threads_updated_at
before update on chat_threads
for each row
execute procedure update_timestamp_column();

alter table profiles enable row level security;
alter table chat_threads enable row level security;
alter table chat_messages enable row level security;

drop policy if exists "profiles_select_own" on profiles;
create policy "profiles_select_own" on profiles
for select using (auth.uid() = id);

drop policy if exists "profiles_update_own" on profiles;
create policy "profiles_update_own" on profiles
for update using (auth.uid() = id);

drop policy if exists "threads_select_own" on chat_threads;
create policy "threads_select_own" on chat_threads
for select using (auth.uid() = user_id);

drop policy if exists "threads_insert_own" on chat_threads;
create policy "threads_insert_own" on chat_threads
for insert with check (auth.uid() = user_id);

drop policy if exists "threads_update_own" on chat_threads;
create policy "threads_update_own" on chat_threads
for update using (auth.uid() = user_id);

drop policy if exists "messages_select_own_thread" on chat_messages;
create policy "messages_select_own_thread" on chat_messages
for select using (
    exists (
        select 1
        from chat_threads t
        where t.id = chat_messages.thread_id and t.user_id = auth.uid()
    )
);

drop policy if exists "messages_insert_own_thread" on chat_messages;
create policy "messages_insert_own_thread" on chat_messages
for insert with check (
    exists (
        select 1
        from chat_threads t
        where t.id = chat_messages.thread_id and t.user_id = auth.uid()
    )
);

create or replace function public.handle_new_auth_user()
returns trigger as $$
begin
    insert into public.profiles (id, email)
    values (new.id, new.email)
    on conflict (id) do nothing;
    return new;
end;
$$ language plpgsql security definer;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
after insert on auth.users
for each row
execute procedure public.handle_new_auth_user();
