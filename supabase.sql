-- Kör hela filen i Supabases SQL Editor efter att ha skapat ett projekt.
-- Tabellerna ligger utanför det exponerade public-schemat.
create schema if not exists art_vault_private;
revoke all on schema art_vault_private from public, anon, authenticated;

create table if not exists art_vault_private.visitors (
    visitor_id uuid primary key
);

create table if not exists art_vault_private.messages (
    id bigint generated always as identity primary key,
    name text not null check (char_length(btrim(name)) between 1 and 80),
    message text not null check (char_length(btrim(message)) between 1 and 1000),
    created_at timestamptz not null default now()
);

create index if not exists art_vault_messages_order
    on art_vault_private.messages (created_at desc, id desc);

revoke all on all tables in schema art_vault_private from public, anon, authenticated;

create or replace function public.art_vault_visit(visitor_id uuid)
returns bigint
language plpgsql
security definer
set search_path = ''
as $$
begin
    if visitor_id is null then
        raise exception 'visitor_id krävs';
    end if;
    insert into art_vault_private.visitors (visitor_id)
        values ($1) on conflict do nothing;
    return (select count(*) from art_vault_private.visitors);
end;
$$;

create or replace function public.art_vault_visitor_count()
returns bigint
language sql
security definer
set search_path = ''
as $$
    select count(*) from art_vault_private.visitors;
$$;

create or replace function public.art_vault_messages(page_number integer)
returns table (name text, message text, created_at timestamptz)
language plpgsql
security definer
set search_path = ''
as $$
begin
    if page_number is null or page_number < 0 or page_number > 100000 then
        raise exception 'Ogiltigt sidnummer';
    end if;
    return query
        select m.name, m.message, m.created_at
        from art_vault_private.messages as m
        order by m.created_at desc, m.id desc
        limit 7 offset page_number * 6;
end;
$$;

create or replace function public.art_vault_add_message(author_name text, greeting text)
returns boolean
language plpgsql
security definer
set search_path = ''
as $$
begin
    insert into art_vault_private.messages (name, message)
        values (btrim(author_name), btrim(greeting));
    return true;
end;
$$;

revoke all on function public.art_vault_visit(uuid) from public;
revoke all on function public.art_vault_visitor_count() from public;
revoke all on function public.art_vault_messages(integer) from public;
revoke all on function public.art_vault_add_message(text, text) from public;
grant execute on function public.art_vault_visit(uuid) to anon, authenticated;
grant execute on function public.art_vault_visitor_count() to anon, authenticated;
grant execute on function public.art_vault_messages(integer) to anon, authenticated;
grant execute on function public.art_vault_add_message(text, text) to anon, authenticated;
