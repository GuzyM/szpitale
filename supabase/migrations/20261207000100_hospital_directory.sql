-- Public directory of hospital operators. Source: RPWDL/KRS workbook, 2026-11-03.
create table public.hospital_directory (
    id uuid primary key default gen_random_uuid(),
    legal_name text not null check (length(trim(legal_name)) > 0),
    city text not null,
    krs text unique check (krs ~ '^[0-9]{10}$'),
    nip text unique check (nip ~ '^[0-9]{10}$'),
    regon text check (regon ~ '^([0-9]{9}|[0-9]{14})$'),
    source_name text not null,
    source_date date not null
);

alter table public.hospital_directory enable row level security;
revoke all on public.hospital_directory from public, anon, authenticated;
grant select on public.hospital_directory to anon, authenticated;
create policy directory_read on public.hospital_directory
    for select to anon, authenticated using (true);

insert into public.hospital_directory (legal_name, city, krs, nip, regon, source_name, source_date)
values ('Samodzielny Publiczny Zakład Opieki Zdrowotnej Szpital Uniwersytecki w Krakowie',
        'Kraków', '0000024155', '6751199442', '000288685',
        'Szpitale_Polska_KRS_2026-11-03.xlsx / Podmioty KRS', date '2026-11-03');
