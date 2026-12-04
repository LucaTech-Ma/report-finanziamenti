-- Report Finanziamenti, pagina «Mercato»: la tabella dei report Federauto.
-- Da incollare una volta in Supabase > SQL Editor > New query, poi "Run", dopo 01_schema.sql.
-- Si può rilanciare senza danni. Stesse regole dei mesi: leggono editori e lettori, scrive solo l'editore.

-- Un report Federauto per riga: vendite a privati e società dei marchi del concessionario (prepara_mercato.py).
create table if not exists public.mercato (
  aggiornamento text primary key check (aggiornamento ~ '^\d{4}-\d{2}-\d{2}$'),
  dati jsonb not null,
  aggiornato timestamptz not null default now()
);

alter table public.mercato enable row level security;
revoke all on public.mercato from anon;
grant select, insert, update, delete on public.mercato to authenticated;

drop policy if exists "leggono editori e lettori" on public.mercato;
create policy "leggono editori e lettori" on public.mercato
  for select to authenticated using (public.mio_ruolo() in ('editore', 'lettore'));

drop policy if exists "scrive solo l'editore" on public.mercato;
create policy "scrive solo l'editore" on public.mercato
  for all to authenticated using (public.mio_ruolo() = 'editore') with check (public.mio_ruolo() = 'editore');
