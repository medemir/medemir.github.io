-- Cursusresultaten voor medemir.github.io
-- Plak dit hele bestand in Supabase: SQL Editor > New query > Run.
-- Je kunt het veilig opnieuw draaien (het maakt alleen aan wat nog niet bestaat
-- en vervangt de functies).
--
-- Veiligheid in het kort:
-- * Studenten (rol "anon", de publieke sleutel in de website) kunnen NIETS direct lezen of
--   schrijven. Ze gebruiken alleen de functies hieronder, die controleren wie ze zijn
--   via een geheime sleutel die alleen in hun eigen browser staat.
-- * Alleen ingelogde beheerders (e-mail in de tabel beheerders) kunnen alles lezen en
--   deelnemers verwijderen.

-- ---------- tabellen ----------
create table if not exists public.deelnemers (
  id          uuid primary key default gen_random_uuid(),
  sleutel     uuid not null default gen_random_uuid(),
  naam        text,
  email       text,
  anoniem     boolean not null default true,
  aangemaakt  timestamptz not null default now(),
  constraint naam_lengte  check (naam is null or char_length(naam) between 2 and 60),
  constraint email_vorm   check (email is null or (char_length(email) <= 120 and email ~* '^[^@\s]+@[^@\s]+\.[^@\s]+$'))
);
create unique index if not exists deelnemers_naam_uniek on public.deelnemers (lower(naam)) where naam is not null;

create table if not exists public.voortgang (
  deelnemer       uuid not null references public.deelnemers(id) on delete cascade,
  cursus          text not null check (cursus ~ '^[a-z0-9-]{2,40}$'),
  modules_af      int  not null default 0,
  modules_totaal  int  not null default 0,
  quiz_goed       int  not null default 0,
  quiz_totaal     int  not null default 0,
  eindtoets       int,                       -- beste score in procenten (null = geen eindtoets in deze cursus)
  xp              int  not null default 0,
  details         jsonb not null default '{}'::jsonb,
  bijgewerkt      timestamptz not null default now(),
  primary key (deelnemer, cursus)
);

create table if not exists public.certificaten (
  code        text primary key,
  deelnemer   uuid not null references public.deelnemers(id) on delete cascade,
  cursus      text not null,
  naam        text not null,
  score       int  not null,
  uitgegeven  timestamptz not null default now(),
  unique (deelnemer, cursus)
);

create table if not exists public.beheerders (
  email text primary key
);

-- ---------- rechten: alles dicht, dan gericht open ----------
alter table public.deelnemers   enable row level security;
alter table public.voortgang    enable row level security;
alter table public.certificaten enable row level security;
alter table public.beheerders   enable row level security;
revoke all on public.deelnemers, public.voortgang, public.certificaten, public.beheerders from anon;

create or replace function public.is_beheerder() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.beheerders b where lower(b.email) = lower(coalesce(auth.jwt() ->> 'email', '')));
$$;

drop policy if exists beheer_lezen_deelnemers on public.deelnemers;
create policy beheer_lezen_deelnemers on public.deelnemers for select to authenticated using (public.is_beheerder());
drop policy if exists beheer_wissen_deelnemers on public.deelnemers;
create policy beheer_wissen_deelnemers on public.deelnemers for delete to authenticated using (public.is_beheerder());
drop policy if exists beheer_lezen_voortgang on public.voortgang;
create policy beheer_lezen_voortgang on public.voortgang for select to authenticated using (public.is_beheerder());
drop policy if exists beheer_lezen_cert on public.certificaten;
create policy beheer_lezen_cert on public.certificaten for select to authenticated using (public.is_beheerder());
drop policy if exists beheer_eigen_rij on public.beheerders;
create policy beheer_eigen_rij on public.beheerders for select to authenticated using (lower(email) = lower(coalesce(auth.jwt() ->> 'email', '')));
revoke all on public.deelnemers, public.voortgang, public.certificaten, public.beheerders from authenticated;
grant delete on public.deelnemers to authenticated;
grant select (id, naam, email, anoniem, aangemaakt) on public.deelnemers to authenticated;  -- de geheime sleutel blijft onleesbaar
grant select on public.voortgang, public.certificaten, public.beheerders to authenticated;

-- ---------- functies voor studenten ----------
create or replace function public._check(p_id uuid, p_sleutel uuid) returns public.deelnemers
language plpgsql stable security definer set search_path = public as $$
declare d public.deelnemers;
begin
  select * into d from public.deelnemers where id = p_id and sleutel = p_sleutel;
  if not found then raise exception 'onbekende_deelnemer'; end if;
  return d;
end $$;
revoke all on function public._check(uuid, uuid) from public, anon, authenticated;

-- Aanmelden. Zonder naam = anoniem. Met p_id/p_sleutel wordt een bestaande (anonieme)
-- deelnemer omgezet naar een deelnemer met naam, zodat de resultaten behouden blijven.
create or replace function public.registreer(p_naam text default null, p_email text default null,
                                             p_id uuid default null, p_sleutel uuid default null)
returns json language plpgsql security definer set search_path = public as $$
declare d public.deelnemers; v_naam text := nullif(btrim(p_naam), ''); v_email text := nullif(lower(btrim(p_email)), '');
begin
  if v_naam is null and v_email is not null then raise exception 'naam_nodig'; end if;
  begin
    if p_id is not null then
      perform public._check(p_id, p_sleutel);
      update public.deelnemers set naam = v_naam, email = v_email, anoniem = (v_naam is null)
        where id = p_id returning * into d;
    else
      insert into public.deelnemers (naam, email, anoniem) values (v_naam, v_email, v_naam is null) returning * into d;
    end if;
  exception when unique_violation then raise exception 'naam_bezet';
  end;
  return json_build_object('id', d.id, 'sleutel', d.sleutel, 'naam', d.naam, 'email', d.email, 'anoniem', d.anoniem);
end $$;

-- Voortgang van één cursus opslaan (overschrijft de vorige stand van die cursus).
create or replace function public.bewaar_voortgang(p_id uuid, p_sleutel uuid, p_cursus text,
  p_modules_af int, p_modules_totaal int, p_quiz_goed int, p_quiz_totaal int, p_eindtoets int, p_xp int, p_details jsonb)
returns void language plpgsql security definer set search_path = public as $$
begin
  perform public._check(p_id, p_sleutel);
  if p_details is not null and pg_column_size(p_details) > 20000 then raise exception 'te_groot'; end if;
  insert into public.voortgang as v (deelnemer, cursus, modules_af, modules_totaal, quiz_goed, quiz_totaal, eindtoets, xp, details, bijgewerkt)
  values (p_id, p_cursus, greatest(0, least(p_modules_af, 100)), greatest(0, least(p_modules_totaal, 100)),
          greatest(0, least(p_quiz_goed, 1000)), greatest(0, least(p_quiz_totaal, 1000)),
          case when p_eindtoets is null then null else greatest(0, least(p_eindtoets, 100)) end,
          greatest(0, least(p_xp, 100000)), coalesce(p_details, '{}'::jsonb), now())
  on conflict (deelnemer, cursus) do update set
    modules_af = excluded.modules_af, modules_totaal = excluded.modules_totaal, quiz_goed = excluded.quiz_goed,
    quiz_totaal = excluded.quiz_totaal, eindtoets = excluded.eindtoets, xp = excluded.xp,
    details = excluded.details, bijgewerkt = now();
end $$;

-- Certificaat aanvragen. Alleen voor deelnemers met naam die de eis halen:
-- eindtoets >= 70 %, of (cursus zonder eindtoets) alle modules af met >= 70 % van de quizvragen goed.
create or replace function public.maak_certificaat(p_id uuid, p_sleutel uuid, p_cursus text)
returns json language plpgsql security definer set search_path = public as $$
declare d public.deelnemers; v public.voortgang; c public.certificaten; v_score int; v_code text;
begin
  d := public._check(p_id, p_sleutel);
  if d.anoniem or d.naam is null then raise exception 'anoniem_geen_certificaat'; end if;
  select * into v from public.voortgang where deelnemer = p_id and cursus = p_cursus;
  if not found then raise exception 'geen_resultaten'; end if;
  if v.eindtoets is not null then
    v_score := v.eindtoets;
  elsif v.modules_totaal > 0 and v.modules_af >= v.modules_totaal and v.quiz_totaal > 0 then
    v_score := round(100.0 * v.quiz_goed / v.quiz_totaal);
  else
    raise exception 'nog_niet_gehaald';
  end if;
  if v_score < 70 then raise exception 'nog_niet_gehaald'; end if;
  select * into c from public.certificaten where deelnemer = p_id and cursus = p_cursus;
  if found then
    update public.certificaten set score = greatest(score, v_score), naam = d.naam where code = c.code returning * into c;
  else
    v_code := upper(substr(replace(gen_random_uuid()::text, '-', ''), 1, 4) || '-' || substr(replace(gen_random_uuid()::text, '-', ''), 1, 4));
    insert into public.certificaten (code, deelnemer, cursus, naam, score) values (v_code, p_id, p_cursus, d.naam, v_score) returning * into c;
  end if;
  return json_build_object('code', c.code, 'naam', c.naam, 'cursus', c.cursus, 'score', c.score, 'uitgegeven', c.uitgegeven);
end $$;

-- Iedereen kan een certificaatcode controleren (toont alleen naam, cursus, score en datum).
create or replace function public.controleer_certificaat(p_code text)
returns json language sql stable security definer set search_path = public as $$
  select json_build_object('naam', naam, 'cursus', cursus, 'score', score, 'uitgegeven', uitgegeven)
  from public.certificaten where code = upper(btrim(p_code));
$$;

-- Een student kan zijn eigen gegevens volledig laten verwijderen (AVG).
create or replace function public.verwijder_mij(p_id uuid, p_sleutel uuid)
returns void language plpgsql security definer set search_path = public as $$
begin
  perform public._check(p_id, p_sleutel);
  delete from public.deelnemers where id = p_id;
end $$;

revoke all on function public.registreer(text, text, uuid, uuid) from public;
revoke all on function public.bewaar_voortgang(uuid, uuid, text, int, int, int, int, int, int, jsonb) from public;
revoke all on function public.maak_certificaat(uuid, uuid, text) from public;
revoke all on function public.controleer_certificaat(text) from public;
revoke all on function public.verwijder_mij(uuid, uuid) from public;
grant execute on function public.registreer(text, text, uuid, uuid) to anon, authenticated;
grant execute on function public.bewaar_voortgang(uuid, uuid, text, int, int, int, int, int, int, jsonb) to anon, authenticated;
grant execute on function public.maak_certificaat(uuid, uuid, text) to anon, authenticated;
grant execute on function public.controleer_certificaat(text) to anon, authenticated;
grant execute on function public.verwijder_mij(uuid, uuid) to anon, authenticated;
grant execute on function public.is_beheerder() to authenticated;

-- ---------- jezelf als beheerder toevoegen ----------
-- Vervang het e-mailadres door het adres waarmee je in Supabase een gebruiker aanmaakt:
-- insert into public.beheerders (email) values ('jouw@email.nl') on conflict do nothing;
