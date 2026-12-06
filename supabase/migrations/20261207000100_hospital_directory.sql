-- Extend the restored HospitalAPP schema used by financial_reports.
alter table public.hospitals add column if not exists regon text,
    add column if not exists source_name text,
    add column if not exists source_date date;
revoke all on public.hospitals from public, anon, authenticated;
grant select on public.hospitals to anon, authenticated;

insert into public.hospitals (krs, nip, regon, name, city, province, source_name, source_date)
values ('0000024155', '6751199442', '000288685',
        'Samodzielny Publiczny Zakład Opieki Zdrowotnej Szpital Uniwersytecki w Krakowie',
        'Kraków', 'małopolskie', 'Szpitale_Polska_KRS_2026-11-03.xlsx / Podmioty KRS', date '2026-11-03')
on conflict (krs) do nothing;
