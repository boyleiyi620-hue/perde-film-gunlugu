create extension if not exists "uuid-ossp";
create extension if not exists pg_trgm;

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  username text unique,
  display_name text,
  bio text default '',
  avatar_url text,
  cover_url text,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create or replace function public.handle_new_user()
returns trigger as $$
begin
  insert into public.profiles (id, username, display_name, avatar_url)
  values (
    new.id,
    coalesce(new.raw_user_meta_data->>'username', split_part(new.email,'@',1)),
    coalesce(new.raw_user_meta_data->>'display_name', split_part(new.email,'@',1)),
    new.raw_user_meta_data->>'avatar_url'
  )
  on conflict (id) do nothing;
  return new;
end;
$$ language plpgsql security definer;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute procedure public.handle_new_user();

create table if not exists public.titles (
  id bigint generated always as identity primary key,
  external_id text,
  source text default 'itunes',
  media_type text not null default 'movie' check (media_type in ('movie','tv')),
  title text not null,
  original_title text,
  year integer,
  director text,
  poster_url text,
  backdrop_url text,
  overview text,
  genres text[] default '{}',
  runtime_min integer,
  vote numeric(3,1),
  num_votes integer default 0,
  created_at timestamptz default now(),
  unique(source, external_id)
);
create index if not exists titles_title_idx on public.titles (title);
create index if not exists titles_year_idx on public.titles (year desc);
create index if not exists titles_media_type_idx on public.titles (media_type);
create index if not exists titles_votes_idx on public.titles (num_votes desc);
create index if not exists titles_title_trgm_idx on public.titles using gin (title gin_trgm_ops);
create index if not exists titles_original_title_trgm_idx on public.titles using gin (original_title gin_trgm_ops);
create index if not exists titles_genres_gin_idx on public.titles using gin (genres);

create table if not exists public.logs (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references public.profiles(id) on delete cascade,
  title_id bigint not null references public.titles(id) on delete cascade,
  status text not null default 'watched' check (status in ('watched','watching','dropped')),
  rating numeric(2,1) check (rating >= 0 and rating <= 5),
  review text default '',
  watched_on date default current_date,
  liked boolean default false,
  rewatch boolean default false,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);
create index if not exists logs_user_id_idx on public.logs(user_id);
create index if not exists logs_title_id_idx on public.logs(title_id);
create index if not exists logs_watched_on_idx on public.logs(watched_on desc);

create table if not exists public.watchlist (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references public.profiles(id) on delete cascade,
  title_id bigint not null references public.titles(id) on delete cascade,
  added_at timestamptz default now(),
  unique(user_id, title_id)
);

create table if not exists public.shelves (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references public.profiles(id) on delete cascade,
  name text not null,
  description text default '',
  is_public boolean default true,
  created_at timestamptz default now()
);

create table if not exists public.shelf_items (
  id uuid primary key default uuid_generate_v4(),
  shelf_id uuid not null references public.shelves(id) on delete cascade,
  title_id bigint not null references public.titles(id) on delete cascade,
  note text default '',
  position integer default 0,
  added_at timestamptz default now(),
  unique(shelf_id, title_id)
);

create table if not exists public.friendships (
  id uuid primary key default uuid_generate_v4(),
  requester_id uuid not null references public.profiles(id) on delete cascade,
  addressee_id uuid not null references public.profiles(id) on delete cascade,
  status text not null default 'pending' check (status in ('pending','accepted','blocked')),
  created_at timestamptz default now(),
  unique(requester_id, addressee_id),
  check (requester_id <> addressee_id)
);
create index if not exists friendships_addressee_idx on public.friendships(addressee_id);

create table if not exists public.shared_lists (
  id uuid primary key default uuid_generate_v4(),
  owner_id uuid not null references public.profiles(id) on delete cascade,
  name text not null,
  description text default '',
  created_at timestamptz default now()
);

create table if not exists public.shared_list_members (
  list_id uuid not null references public.shared_lists(id) on delete cascade,
  user_id uuid not null references public.profiles(id) on delete cascade,
  role text not null default 'member' check (role in ('owner','member')),
  joined_at timestamptz default now(),
  primary key (list_id, user_id)
);

create table if not exists public.shared_list_items (
  id uuid primary key default uuid_generate_v4(),
  list_id uuid not null references public.shared_lists(id) on delete cascade,
  title_id bigint not null references public.titles(id) on delete cascade,
  added_by uuid references public.profiles(id),
  planned_for date,
  note text default '',
  position integer default 0,
  created_at timestamptz default now(),
  unique(list_id, title_id)
);

create table if not exists public.shared_list_votes (
  item_id uuid not null references public.shared_list_items(id) on delete cascade,
  user_id uuid not null references public.profiles(id) on delete cascade,
  value smallint not null default 1 check (value in (-1, 1)),
  created_at timestamptz default now(),
  primary key (item_id, user_id)
);

create table if not exists public.notifications (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references public.profiles(id) on delete cascade,
  type text not null,
  actor_id uuid references public.profiles(id) on delete set null,
  payload jsonb default '{}',
  read boolean default false,
  created_at timestamptz default now()
);
create index if not exists notifications_user_idx on public.notifications(user_id, created_at desc);

create or replace function public.touch_updated_at()
returns trigger as $$
begin
  new.updated_at = now();
  return new;
end;
$$ language plpgsql;

drop trigger if exists profiles_updated_at on public.profiles;
create trigger profiles_updated_at before update on public.profiles
  for each row execute procedure public.touch_updated_at();
drop trigger if exists logs_updated_at on public.logs;
create trigger logs_updated_at before update on public.logs
  for each row execute procedure public.touch_updated_at();
