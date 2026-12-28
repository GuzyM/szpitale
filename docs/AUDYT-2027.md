# HospitalAPP · audyt wydania 2.0.1 i plan na 2027

**28 grudnia 2026** · [Stan wyjściowy 788f24d](https://github.com/GuzyM/szpitale/tree/788f24de43039bbe806320dc6744abe7657585fc) · [Uruchomienie](../README.md) · [Praca z agentami](../AGENTS.md)

## Decyzja produktowa

Pierwszy cel na styczeń to wiarygodna odpowiedź na pytanie „Ile wynosi wycena tej grupy według załącznika właściwego dla mojego okresu?”. Pierwszy nowy moduł powinien odpowiadać na pytanie „Jak zmienił się wynik szpitala i skąd pochodzi każda porównywana kwota?”. Oba zadania wymagają zachowania wersji danych. Obecna PWA wystarczy do przetestowania tych ścieżek na telefonie.

**Gotowość.** Wydanie nadaje się do testów kalkulatorów i analizy danych historycznych. Katalog JGP pozostaje wersją z lipca 2026 r. Wyszukiwarka nie potwierdza grupy do rozliczenia. Porównania finansowe placówek, automatyczny dobór umowy i synchronizacja między urządzeniami wymagają osobnych wdrożeń.

## Co sprawdzono

Przegląd objął kod ładowany w przeglądarce, dane statyczne, klienta Data Hub, proces budowy, synchronizację MZ, harmonogramy i historię wykonania GitHub Actions. Porównano też zakres gałęzi backendu i iOS z główną gałęzią. Sprawdzono lokalny artefakt publiczny. Wynik nie obejmuje certyfikacji klinicznej, kontroli wszystkich załączników NFZ, testu na fizycznym iPhonie ani potwierdzenia stanu zewnętrznej bazy.

| Obszar | Dowód i wpływ na użytkownika | Decyzja |
| --- | --- | --- |
| Aktualność JGP | [Metadane](../data/jgp-data-meta.js) wskazują 74/2026/DSOZ. W [BAW NFZ](https://baw.nfz.gov.pl/NFZ/document/44042/) występuje późniejsza zmiana 102/2026/DSOZ. To przesłanka do porównania załączników. Sam numer zmiany nie określa, które grupy lub taryfy się różnią. | **P0.** Wyświetlać wersję archiwalną. W pierwszej kolejności uzgodnić kolejne okresy obowiązywania i pliki źródłowe. |
| Charakterystyki ICD | 748 unikalnych grup, wszystkie mają odpowiadający blok. 627 grup 1a i 121 grup 1ae. W listach jest 10 381 pozycji ICD-9 i 28 925 ICD-10, w tym powtórzenia. Część odwołań traciła wielkość liter. | **P0.** W 2.0.1 przywrócono jednoznaczne powiązania. Resztę ocenić na podstawie arkusza, bez automatycznego przypisywania grup. |
| Współczynniki i umowy | [Dziewięć reguł](../data/nfz-coefficients.js) ma datę 21.07.2026 i starszą podstawę. Cztery wskazują co najmniej jeden kod obecnego katalogu. Profil umowy jest poza aplikacją. | **P0.** Nie stosować reguł automatycznie. Zachować własną cenę i współczynniki użytkownika. Przy każdej regule ustalić daty, zakres i sposób łączenia. |
| Legislacja | [Cztery nieudane pobrania](LEGISLACJA-MZ.md) od 24 do 27 grudnia. Starszy skrypt usuwał wpisy MZ po wypadnięciu z pierwszej osiemdziesiątki. Metadane odczytu i data wykazu to różne informacje. | **Poprawione.** Ponowienia, kontrola danych, zapis atomowy, historia MZ i RCL, oznaczenie kopii offline. Pozostaje monitorowanie spóźnień i zmian strony MZ. |
| Kalkulacje i CSV | Błędy na granicy zaokrąglenia grosza, próg rentowności zawyżony o jeden przypadek, ręczna zmiana przychodu opisana nadal jako kwota z JGP. | **Poprawione.** Obliczenia dziesiętne w newralgicznych miejscach, oznaczenie zmiany, zgodność kwot w eksporcie oraz przekazaniu do scenariusza. |
| Wersjonowanie | Poprzedni README opisywał 1.1, produkt miał 2.0.0, a manifest 1.0.0 i 702 grupy. Walidator sprawdzał przede wszystkim istnienie plików. | **Poprawione.** Produkt 2.0.1, schemat 1.0.0, 748 grup. Kontrole uwzględniają plik blokady, stopkę, worker, kolejność skryptów, kody i liczniki. |
| PWA i utrata zapisów | Brak kont i kopii zapasowej. Możliwe nadpisanie zapisów innej karty, utrata pracy po usunięciu danych strony. | **Częściowo poprawione.** Wstrzymanie zapisu po wykryciu konfliktu i ostrzeżenie. To kontrola przed zapisem, bez transakcyjnej blokady innych kart. Zaplanować lokalny eksport i odtworzenie całego profilu. |
| Mobilność | Przy szerokości 390 px widok płac powodował przewijanie strony o szerokości 524 px. Powrót z innego ekranu mógł pozostawić użytkownika w połowie widoku. | **Poprawione.** Układ płac w pionie, pola przy kwotach, powrót na początek. Nadal potrzebne testy Safari, VoiceOver i wydruku. |
| SRK i płace | 19 sekcji tekstu oraz 20 odpowiedzi. Konfiguracja obejmuje 10 grup płacowych z parametrami na 2026 r. | **P1.** Oddzielić okres od daty odczytu. Nowe podstawy wprowadzić wraz ze źródłem, zachować stare symulacje. |
| Data Hub i backend | [Klient](../data-hub.js) nie jest ładowany przez PWA. 3 przetargi w 2 paczkach bez wartości i wykonawców. [Indeks finansowy](../data-hub/datasets/financial-results/index.json) ma 0 rekordów. | **P1.** Zbudować jeden przepływ ze źródła do widoku. Nie prezentować pustych porównań ani zer zamiast braków. |
| Utrzymanie | [app.js](../app.js) skupia routing, generowanie widoków, eksport i zdarzenia. 18 części JGP zajmuje 3 376 585 bajtów przed kompresją. Są ładowane także przy wejściu do notatek. | **P2.** Rozdzielać widoki przy kolejnych zmianach. Zmierzyć pierwszy start na telefonie i czas pierwszego wyszukiwania ICD przed zmianą ładowania. |
| Publikacja i prywatność | Skrypt budowy kopiuje wskazany zestaw do `dist/`. Repozytorium jest publiczne. Pominięcie pliku w budowie strony nie ogranicza dostępu do pliku w Git. | **P0.** Dane szpitala i użytkownika pozostawić poza repozytorium. Zweryfikować źródło Pages, ponieważ w historii są też uruchomienia „pages build and deployment”. Nie zmieniano ustawień hostingu. |

### Jak odtworzyć wynik audytu ICD

Po `npm ci` uruchom `node scripts/audit_jgp.cjs`. Flaga `--details` dodaje listę par grupa–odwołanie oraz identyfikatory nieosiągalnych list. Punktem odniesienia jest graf z [charakterystyk JGP](../data/jgp-characteristics-meta.js), a nie wszystkie możliwe kryteria kwalifikacji.

| Miara | Przed | Po poprawce |
| --- | ---: | ---: |
| Odwołania bez rozpoznanego klucza spośród 911 | 340 | 253 |
| Grupy z takim odwołaniem | 215 | 142 |
| Listy nieosiągalne z grup spośród 140 | 48 | 25 |
| Pozycje w takich listach | 8 616 | 6 775 |

Korekta uwzględnia wyłącznie jednoznaczne klucze różniące się wielkością liter. Przykładowo wyszukiwanie procedury `36.070` zwraca teraz również kandydata E23G. Liczby w tabeli nie są liczbą błędnych rozliczeń ani brakujących unikalnych kodów. Część pozostałych odwołań to słowa odczytane jako identyfikatory. Przykłady do weryfikacji to A31 i E24G, zwłaszcza odwołania ogólne oraz wyliczenia oddzielone przecinkami.

### Kontrola finansowa na przykładach

| Próba | Oczekiwany wynik |
| --- | --- |
| A02, 11 137 pkt, cena 1,95 zł, mnożnik 1,1 | 23 888,865 zł przed zaokrągleniem i 23 888,87 zł po przeniesieniu |
| Podstawa 8 000,90 zł, współczynnik 1,45 | 11 601,31 zł na etat |
| Przychód 0,30 zł, koszt zmienny 0,20 zł, koszty stałe 1 zł | Próg przy 10 przypadkach, wynik 0 zł przy tym wolumenie |
| 1 000 hospitalizacji, pobyt 5 → 4 dni przy pozostałych założeniach bez zmian | +200 000 zł przy koszcie możliwym do uniknięcia 200 zł i 0 zł przy koszcie 0 zł |

## Co przywrócić i w jakiej kolejności

1. **Wyniki finansowe szpitali.** Pierwszy ekran powinien pokazać pozycję sprawozdania, okres, jednostkę, dokument i porównanie rok do roku. Pozycję bieżącą i kwotę porównawczą przedstawioną w kolejnym sprawozdaniu przechowywać oddzielnie. Przy rozbieżności pokazać obie kwoty.
2. **Umowy NFZ.** Zacząć od zakresu, produktu, planu i historii zmian. Dopasowanie placówki wymaga weryfikacji identyfikatorów i okresu. Powrót ceny umownej do Grupera dopiero po potwierdzeniu zakresu oraz jednostki. Plan kontraktu nie dowodzi wykonania.
3. **Statystyki JGP i katalog poza JGP.** Najpierw porównanie grupy, okresu i województwa, np. N01 w Małopolsce. Dla każdej miary definiować mianownik, pokrycie danych i okres. Katalog świadczeń wprowadzać zakresami z osobnymi zasadami wyceny.
4. **Przetargi.** Wstrzymać powrót do czasu uzyskania danych o rozstrzygnięciu, częściach zamówienia, kwotach, VAT i wykonawcach. Trzy niepełne rekordy nie wystarczą do porównywania cen.

## Plan realizacji 2027

Terminy są rekomendacją. Kolejny etap rozpoczyna się po spełnieniu kryteriów jakości poprzedniego.

| Okres | Zakres | Kryterium odbioru |
| --- | --- | --- |
| Styczeń, tygodnie 1–2 | Audyt wszystkich zmian NFZ od wczytanego wydania. Pobrać właściwe arkusze dla wybranego okresu. Zastąpić stałe metadane importera parametrami. Przygotować zestawienie dodanych, usuniętych i zmienionych grup oraz reguł. | Każdy zestaw ma źródło, identyfikator, sumę kontrolną i okres. Każda różnica ma decyzję. Nowy katalog nie zastępuje wcześniejszego przed akceptacją. |
| Styczeń, tygodnie 3–4 | Naprawić rozpoznawanie list i sprawdzić 10 przypadków referencyjnych, w tym 1ae, brak trybu, ICD-9, ICD-10 i pozycje wycofane. Dodać kontrolę przerw w MZ oraz test aktualizacji PWA. | 10/10 oczekiwanych wyników potwierdzonych ze źródłem. Dla każdej niedostępnej listy jest wyjaśnienie albo jawne ostrzeżenie. Przetestowano cofnięcie wydania i błędną odpowiedź MZ. |
| Luty–marzec | Wspólny katalog podmiotów i pierwszy import eKRS. Zweryfikować [PR #1](https://github.com/GuzyM/szpitale/pull/1), istniejący schemat, uprawnienia, kopię i odtworzenie. Powiązać KRS, REGON, NIP, księgę RPWDL oraz kod świadczeniodawcy z datami obowiązywania. | Jeden szpital od XML do widoku. Dwukrotny import nie tworzy duplikatów. Aktywa, pasywa i wynik zgadzają się z dokumentem do jednostki źródłowej. Druga placówka sprawdza różne wartości porównawcze. |
| II kwartał | Wyniki dla grupy porównawczej oraz umowy NFZ. Paginacja, wznowienie importu, kolejka ręcznej akceptacji, historia aneksów, eksport. | Minimum 5 zweryfikowanych placówek i 2 lata. Pochodzenie każdej kwoty dostępne z widoku. Powtórzenie importu daje te same wartości. Pokrycie szczegółów umów podane liczbowo. |
| III kwartał | Statystyki JGP, rejestr komunikatów NFZ, MZ i materiałów AOTMiT. Powiązać dokument z produktem i kalkulatorem wpływu. | Jedna zmiana od źródła przez wersję poprzednią i nową po wpływ na zadany wolumen. Przykład roboczy odróżnia projekt taryfy od wartości ostatecznej. |
| IV kwartał | Pilotaż controllingu. Połączyć problem, rekomendację, decyzję, osobę odpowiedzialną, termin oraz efekt planowany i osiągnięty. Przetestować kopię i przywracanie danych użytkownika. | Trzy osoby samodzielnie wykonują zadanie. Mediana czasu do wyceny JGP poniżej minuty. Co najmniej jedna decyzja rozliczona po czasie z udokumentowanym wynikiem. |

### Zasady rozwoju i granice zakresu

- **Jedna ścieżka danych.** Pobranie → walidacja → porównanie wersji → akceptacja → publikacja odczytowa. Dla każdego zbioru zapisywać adres źródła, okres, czas pobrania i ostatniej udanej kontroli, liczbę rekordów i przyczynę odrzucenia. Utrzymać ostatnią poprawną wersję wraz z widoczną datą.
- **Podział odpowiedzialności.** Osoba odpowiedzialna za dane potwierdza okres i dopasowanie. Programista utrzymuje importer, testy i odtworzenie. Użytkownik merytoryczny zatwierdza wynik na przykładzie. Agent może przygotować porównanie, lecz nie rozstrzyga spornych reguł rozliczeń.
- **Backend.** Migracja w PR #1 rozszerza istniejącą tabelę `public.hospitals` i zakłada działające ograniczenie unikalności KRS. Sprawdzić stan docelowy przed uruchomieniem. Dla anonimowego odczytu dopuścić wyłącznie publiczne dane. Oddzielić dane organizacji, zapisy użytkownika i publiczne publikacje. Brak wdrożenia migracji w tym wydaniu.
- **AI.** Najpierw porównać treść kodem. Model może przygotować opis różnic tylko dla nowych albo zmienionych materiałów. Każda teza musi prowadzić do fragmentu źródła. Kwoty obliczać funkcją na jawnych parametrach. Do publicznej wersji nie podłączać dokumentacji pacjentów ani danych kadrowych.
- **SOR.** Warunkiem pilotażu jest stabilne źródło z czasem pomiaru i rozróżnieniem oczekujących na pierwszy kontakt od wszystkich osób na oddziale. Sprawdzić jeden zakończony dyżur. Brak pomiaru wyświetlać jako brak danych.
- **iOS.** Na sprawdzonej gałęzi przygotowań TestFlight brak projektu natywnego. Decyzję o osobnej aplikacji poprzedzić testami offline, instalacji, obsługi plików i powiadomień na urządzeniu. Nie deklarować gotowości do App Store.

## Jak mierzyć postęp

Na koniec miesiąca raportować udział wartości z dostępnym dokumentem źródłowym, liczbę niewyjaśnionych różnic, liczbę przekroczeń 36 godzin w aktualizacji MZ i czas wykonania trzech zadań przez testerów. Raport powinien zawierać także awarie i pominięte kontrole. Wskaźniki wdrażać bez gromadzenia prywatnych notatek i treści kalkulacji.

**Kontrola wydania 2.0.1.** Lokalnie sprawdzono 30 testów Python i 47 Node.js, walidację Data Hub, budowę 38 zasobów oraz dodatkowego `.nojekyll`. W Chromium na szerokościach 320, 390 i 1 280 px sprawdzono osiem widoków i archiwum UD439, eksport wyceny, zapis wariantu, ponowne otwarcie i odczyt przy niedostępności serwera. Opisane testy nie zastępują ręcznej kontroli medycznych warunków kwalifikacji.
