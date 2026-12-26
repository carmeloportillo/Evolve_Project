-- Datos del panel y quién puede verlos
create table public.panel_acceso (
  email text primary key check (email = lower(email)),
  nombre text not null
);
create table public.panel_datos (
  id text primary key,
  filas jsonb not null check (jsonb_typeof(filas) = 'array'),
  actualizado timestamptz not null default now()
);
alter table public.panel_acceso enable row level security;
alter table public.panel_datos enable row level security;
revoke all on public.panel_acceso, public.panel_datos from anon, authenticated;
grant select on public.panel_acceso, public.panel_datos to authenticated;

-- Solo cuenta quien ha entrado con Google y está en la lista
create policy "cada uno ve su acceso" on public.panel_acceso for select to authenticated
  using (email = lower((select auth.jwt()) ->> 'email') and (select auth.jwt()) -> 'app_metadata' -> 'providers' ? 'google');
create policy "con acceso ve los datos" on public.panel_datos for select to authenticated
  using (exists (select 1 from public.panel_acceso));

-- La actualización automática solo puede llamar a esta función, con su clave
create schema panel_privado;
revoke all on schema panel_privado from public;
create table panel_privado.clave (hash bytea not null, creada timestamptz not null default now());

create function panel_privado.nueva_clave() returns text language plpgsql set search_path = '' as $$
declare c text := replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', '');
begin
  delete from panel_privado.clave where true;
  insert into panel_privado.clave (hash) values (sha256(convert_to(c, 'UTF8')));
  return c;
end $$;
revoke all on function panel_privado.nueva_clave() from public;

create function public.panel_guardar(clave text, items jsonb, hitos jsonb) returns void
language plpgsql security definer set search_path = '' as $$
begin
  if not exists (select 1 from panel_privado.clave k where k.hash = sha256(convert_to(clave, 'UTF8'))) then
    raise exception 'clave no válida' using errcode = '42501';
  end if;
  if coalesce(jsonb_array_length(items), 0) = 0 or coalesce(jsonb_array_length(hitos), 0) = 0 then
    raise exception 'datos vacíos';
  end if;
  insert into public.panel_datos (id, filas) values ('items', items), ('hitos', hitos)
    on conflict (id) do update set filas = excluded.filas, actualizado = now();
end $$;
revoke all on function public.panel_guardar(text, jsonb, jsonb) from public, authenticated;
grant execute on function public.panel_guardar(text, jsonb, jsonb) to anon;
