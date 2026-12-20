alter table public.profiles enable row level security;
alter table public.titles enable row level security;
alter table public.logs enable row level security;
alter table public.watchlist enable row level security;
alter table public.shelves enable row level security;
alter table public.shelf_items enable row level security;
alter table public.friendships enable row level security;
alter table public.shared_lists enable row level security;
alter table public.shared_list_members enable row level security;
alter table public.shared_list_items enable row level security;
alter table public.shared_list_votes enable row level security;
alter table public.notifications enable row level security;

-- profiles
drop policy if exists "profiles_select" on public.profiles;
create policy "profiles_select" on public.profiles for select using (true);
drop policy if exists "profiles_update" on public.profiles;
create policy "profiles_update" on public.profiles for update using (auth.uid() = id);
drop policy if exists "profiles_insert" on public.profiles;
create policy "profiles_insert" on public.profiles for insert with check (auth.uid() = id);

-- titles
drop policy if exists "titles_select" on public.titles;
create policy "titles_select" on public.titles for select using (true);
drop policy if exists "titles_insert" on public.titles;
create policy "titles_insert" on public.titles for insert to authenticated with check (true);
drop policy if exists "titles_update" on public.titles;
create policy "titles_update" on public.titles for update to authenticated using (true);

-- logs
drop policy if exists "logs_select" on public.logs;
create policy "logs_select" on public.logs for select using (true);
drop policy if exists "logs_insert" on public.logs;
create policy "logs_insert" on public.logs for insert with check (auth.uid() = user_id);
drop policy if exists "logs_update" on public.logs;
create policy "logs_update" on public.logs for update using (auth.uid() = user_id);
drop policy if exists "logs_delete" on public.logs;
create policy "logs_delete" on public.logs for delete using (auth.uid() = user_id);

-- watchlist
drop policy if exists "watchlist_select" on public.watchlist;
create policy "watchlist_select" on public.watchlist for select using (auth.uid() = user_id);
drop policy if exists "watchlist_insert" on public.watchlist;
create policy "watchlist_insert" on public.watchlist for insert with check (auth.uid() = user_id);
drop policy if exists "watchlist_delete" on public.watchlist;
create policy "watchlist_delete" on public.watchlist for delete using (auth.uid() = user_id);

-- shelves
drop policy if exists "shelves_select" on public.shelves;
create policy "shelves_select" on public.shelves for select using (is_public or auth.uid() = user_id);
drop policy if exists "shelves_insert" on public.shelves;
create policy "shelves_insert" on public.shelves for insert with check (auth.uid() = user_id);
drop policy if exists "shelves_update" on public.shelves;
create policy "shelves_update" on public.shelves for update using (auth.uid() = user_id);
drop policy if exists "shelves_delete" on public.shelves;
create policy "shelves_delete" on public.shelves for delete using (auth.uid() = user_id);

-- shelf_items
drop policy if exists "shelf_items_select" on public.shelf_items;
create policy "shelf_items_select" on public.shelf_items for select using (
  exists (select 1 from public.shelves s where s.id = shelf_id and (s.is_public or s.user_id = auth.uid()))
);
drop policy if exists "shelf_items_insert" on public.shelf_items;
create policy "shelf_items_insert" on public.shelf_items for insert with check (
  exists (select 1 from public.shelves s where s.id = shelf_id and s.user_id = auth.uid())
);
drop policy if exists "shelf_items_delete" on public.shelf_items;
create policy "shelf_items_delete" on public.shelf_items for delete using (
  exists (select 1 from public.shelves s where s.id = shelf_id and s.user_id = auth.uid())
);

-- friendships
drop policy if exists "friendships_select" on public.friendships;
create policy "friendships_select" on public.friendships for select
  using (auth.uid() = requester_id or auth.uid() = addressee_id);
drop policy if exists "friendships_insert" on public.friendships;
create policy "friendships_insert" on public.friendships for insert
  with check (auth.uid() = requester_id);
drop policy if exists "friendships_update" on public.friendships;
create policy "friendships_update" on public.friendships for update
  using (auth.uid() = requester_id or auth.uid() = addressee_id);
drop policy if exists "friendships_delete" on public.friendships;
create policy "friendships_delete" on public.friendships for delete
  using (auth.uid() = requester_id or auth.uid() = addressee_id);

-- shared_lists
drop policy if exists "shared_lists_select" on public.shared_lists;
create policy "shared_lists_select" on public.shared_lists for select using (
  owner_id = auth.uid() or exists (
    select 1 from public.shared_list_members m where m.list_id = id and m.user_id = auth.uid()
  )
);
drop policy if exists "shared_lists_insert" on public.shared_lists;
create policy "shared_lists_insert" on public.shared_lists for insert with check (auth.uid() = owner_id);
drop policy if exists "shared_lists_update" on public.shared_lists;
create policy "shared_lists_update" on public.shared_lists for update using (auth.uid() = owner_id);
drop policy if exists "shared_lists_delete" on public.shared_lists;
create policy "shared_lists_delete" on public.shared_lists for delete using (auth.uid() = owner_id);

-- shared_list_members
drop policy if exists "sl_members_select" on public.shared_list_members;
create policy "sl_members_select" on public.shared_list_members for select using (
  user_id = auth.uid() or exists (select 1 from public.shared_lists l where l.id = list_id and l.owner_id = auth.uid())
  or exists (select 1 from public.shared_list_members m where m.list_id = list_id and m.user_id = auth.uid())
);
drop policy if exists "sl_members_insert" on public.shared_list_members;
create policy "sl_members_insert" on public.shared_list_members for insert with check (
  exists (select 1 from public.shared_lists l where l.id = list_id and l.owner_id = auth.uid())
  or user_id = auth.uid()
);
drop policy if exists "sl_members_delete" on public.shared_list_members;
create policy "sl_members_delete" on public.shared_list_members for delete using (
  exists (select 1 from public.shared_lists l where l.id = list_id and l.owner_id = auth.uid())
  or user_id = auth.uid()
);

-- shared_list_items
drop policy if exists "sl_items_select" on public.shared_list_items;
create policy "sl_items_select" on public.shared_list_items for select using (
  exists (select 1 from public.shared_list_members m where m.list_id = list_id and m.user_id = auth.uid())
  or exists (select 1 from public.shared_lists l where l.id = list_id and l.owner_id = auth.uid())
);
drop policy if exists "sl_items_insert" on public.shared_list_items;
create policy "sl_items_insert" on public.shared_list_items for insert with check (
  exists (select 1 from public.shared_list_members m where m.list_id = list_id and m.user_id = auth.uid())
  or exists (select 1 from public.shared_lists l where l.id = list_id and l.owner_id = auth.uid())
);
drop policy if exists "sl_items_update" on public.shared_list_items;
create policy "sl_items_update" on public.shared_list_items for update using (
  exists (select 1 from public.shared_list_members m where m.list_id = list_id and m.user_id = auth.uid())
  or exists (select 1 from public.shared_lists l where l.id = list_id and l.owner_id = auth.uid())
);
drop policy if exists "sl_items_delete" on public.shared_list_items;
create policy "sl_items_delete" on public.shared_list_items for delete using (
  exists (select 1 from public.shared_list_members m where m.list_id = list_id and m.user_id = auth.uid())
  or exists (select 1 from public.shared_lists l where l.id = list_id and l.owner_id = auth.uid())
);

-- shared_list_votes
drop policy if exists "sl_votes_select" on public.shared_list_votes;
create policy "sl_votes_select" on public.shared_list_votes for select using (
  exists (select 1 from public.shared_list_items i join public.shared_list_members m on m.list_id = i.list_id
          where i.id = item_id and m.user_id = auth.uid())
  or exists (select 1 from public.shared_list_items i join public.shared_lists l on l.id = i.list_id
          where i.id = item_id and l.owner_id = auth.uid())
);
drop policy if exists "sl_votes_insert" on public.shared_list_votes;
create policy "sl_votes_insert" on public.shared_list_votes for insert with check (auth.uid() = user_id);
drop policy if exists "sl_votes_delete" on public.shared_list_votes;
create policy "sl_votes_delete" on public.shared_list_votes for delete using (auth.uid() = user_id);

-- notifications
drop policy if exists "notif_select" on public.notifications;
create policy "notif_select" on public.notifications for select using (auth.uid() = user_id);
drop policy if exists "notif_update" on public.notifications;
create policy "notif_update" on public.notifications for update using (auth.uid() = user_id);
drop policy if exists "notif_insert" on public.notifications;
create policy "notif_insert" on public.notifications for insert with check (auth.uid() = user_id or auth.uid() is not null);
