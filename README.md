# HospitalAPP 2.0.1

HospitalAPP to instalowalna aplikacja internetowa (PWA) dla osób zajmujących się controllingiem szpitalnym. Pozwala znaleźć grupę JGP, przeliczyć jej wartość według własnej ceny punktu i przenieść wynik do scenariusza kosztowego. Zawiera też rejestr projektów MZ, materiały o rachunku kosztów, symulację wynagrodzeń i notatnik.

**Wersja testerska 2.0.1** · 28.12.2026 · [Audyt i plan 2027](docs/AUDYT-2027.md) · [Instrukcje dla agentów](AGENTS.md) · [Postępowanie po awarii MZ](docs/LEGISLACJA-MZ.md)

> **Uwaga na okres danych.** Wczytany katalog JGP pochodzi z lipca 2026 r. Wyszukiwanie ICD może pomijać niektóre powiązania list. Katalog i kalkulatory służą do analiz. HospitalAPP nie jest produktem NFZ ani certyfikowanym gruperem. Przed wykorzystaniem wyniku sprawdź wersję katalogu, warunki umowy i dokumenty źródłowe. Do aplikacji nie wpisuj danych pacjentów, pracowników ani informacji poufnych.

## Uruchomienie lokalne

W katalogu głównym repozytorium użyj Node.js 22 z npm i Pythona 3.12 dostępnego jako `python3`. Tych wersji używa GitHub Actions. Poniższe polecenia przygotowują i udostępniają lokalnie taki sam zestaw plików jak dla GitHub Pages.

```bash
npm ci
npm run build
python3 -m http.server 8080 --bind 127.0.0.1 --directory dist
```

Otwórz [http://127.0.0.1:8080/](http://127.0.0.1:8080/). Do działania aplikacji wystarczą przeglądarka z JavaScript i serwer statyczny. Nie trzeba zakładać konta, konfigurować bazy, podawać kluczy API ani uruchamiać importerów.

Do pracy na źródłach służy też `npm run serve`. Udostępnia cały katalog roboczy na porcie 8080, domyślnie na wszystkich interfejsach. Używaj go w zaufanym środowisku. Jeśli porównujesz oba serwery, uruchom wersję z `dist/` na innym porcie, np. 8081, aby service worker nie podał poprzedniej wersji plików.

## Co można zrobić

W menu jest osiem widoków. Fragment adresu po `#` otwiera dany widok bez konfiguracji routingu na serwerze.

| Widok | Działanie i zakres |
| --- | --- |
| Pulpit pracy `#pulpit` | Szybkie wyszukiwanie JGP, ulubione grupy, liczniki i podgląd wykazu MZ. Klawisz `/` przenosi kursor do wyszukiwarki. |
| Gruper JGP `#gruper` | Szukanie po kodzie, nazwie, produkcie, ICD-10 lub ICD-9. Filtr dziedziny, do 80 wyników naraz, charakterystyki z listami powiązanymi, zakresy, tryby, punkty i własne współczynniki. |
| Porównanie JGP `#porownanie` | Do trzech grup przy wspólnej cenie punktu, bez współczynników. Porównanie wartości nie przesądza o zamienności klinicznej. |
| Scenariusze kosztowe `#scenariusze` | Przychód z Grupera lub wpisany ręcznie. Porównanie wyniku rocznego, zmiany liczby zajętych osobodni, progu rentowności i marży. Do 30 zapisanych wariantów. |
| Legislacja `#legislacja` | Przeszukiwanie tytułów i opisów, filtry bieżącego wykazu, historii MZ i RCL, pozycji nowych, zmienionych oraz streszczeń, lokalne oznaczenia „Ważne”, „Przeczytane” i „Nie dotyczy”. Dodatkowy widok archiwalny ma adres `#ud439`. |
| Rachunek kosztów `#koszty` | Wyszukiwanie w tekście § 1–10 i dziewięciu załączników oraz w 20 opracowanych pytaniach i odpowiedziach. |
| Wynagrodzenia `#place` | Symulacja dla 10 grup zawodowych. Edytowalne podstawy, etaty i opcjonalny narzut. Wynik za miesiąc, 6 i 12 miesięcy. |
| Notatnik odprawy `#notatki` | Dodawanie notatek, priorytet, oznaczanie wykonania i usuwanie. |

Wydruk obejmuje bieżący widok. Eksport CSV jest dostępny dla wyceny JGP, porównania, scenariusza, wynagrodzeń i notatek. Pliki mają kodowanie UTF-8 z BOM i separator `;`.

### Jak czytać wyniki

- **JGP.** Wyszukiwanie ICD zwraca grupy kandydujące. Wycena to punkty wybranego trybu × cena punktu × łączny współczynnik. Aplikacja sumuje odchylenia od 1 dla pozycji dodawanych, dodaje 1 i mnoży wynik przez pozostałe współczynniki. Cena jest wspólna, współczynniki są przypisane do grupy. Kalkulacja pomija dodatkowe produkty i dopłaty za pobyt ponad limit. Punktacja osobodnia jest widoczna informacyjnie.
- **Scenariusz.** Wynik roczny = wolumen × (przychód na przypadek − inne koszty zmienne na przypadek − dni pobytu × możliwy do uniknięcia koszt dnia) − koszty stałe. Oba warianty mają ten sam wolumen, przychód jednostkowy i koszty stałe. Spadek liczby osobodni nie gwarantuje oszczędności. Model pomija m.in. obłożenie, ryczałt oraz dodatkowe przyjęcia. Przy koszcie dnia 0 zł samo skrócenie pobytu daje 0 zł zmiany wyniku.
- **Wynagrodzenia.** Kalkulator zaokrągla kwoty zasadnicze na etat do groszy przed przemnożeniem różnicy przez etaty. Nie zna faktycznych płac pracowników. Domyślne podstawy 8 181,72 zł i 8 903,56 zł oraz narzut 20,48% pochodzą z konfiguracji na 2026 r. Przed symulacją na 2027 r. sprawdź i wpisz właściwe założenia.

## Źródła i aktualność danych

Daty i liczebności poniżej opisują pliki w sprawdzonej rewizji. Nie potwierdzają aktualności przepisów ani taryf na dzień użycia aplikacji.

| Zbiór | Źródło i sposób aktualizacji |
| --- | --- |
| Katalog i charakterystyki JGP | [NFZ 74/2026/DSOZ](https://baw.nfz.gov.pl/NFZ/document/43942/Zarzadzenie-74_2026_DSOZ) z 23.07.2026, od 01.07.2026 według metadanych. Załącznik 1 zawiera 748 grup (627 w 1a i 121 w 1ae). Dane z załącznika 9 obejmują 140 bloków list i 39 306 pozycji, z możliwymi powtórzeniami kodów. [Metadane katalogu](data/jgp-data-meta.js) i [charakterystyk](data/jgp-characteristics-meta.js). |
| Współczynniki | [Rejestr historyczny](data/nfz-coefficients.js) odwołuje się do 46/2026/DSOZ i [macierzy NFZ](https://www.nfz.gov.pl/aktualnosci/aktualnosci-centrali/komunikat-dla-swiadczeniodawcow-i-tworcow-oprogramowania%2C8872.html). Rejestr sprawdzono 21.07.2026, dwa dni przed wydaniem zarządzenia dla katalogu. Użytkownik sam dodaje wartości i wybiera sposób łączenia. |
| Legislacja MZ | [Wykaz prac legislacyjnych MZ](https://www.gov.pl/web/zdrowie/wykaz-prac-legislacyjnych) → [skrypt rejestru](scripts/sync_mz_register.py) → [lokalny JSON](data/mz-legislation.json). W sprawdzonej rewizji jest 80 wpisów MZ i 11 historycznych wpisów RCL. Opisy nowych pozycji pochodzą z wykazu MZ. |
| Rachunek kosztów | [Dz.U. 2020 poz. 2045](https://eli.gov.pl/eli/DU/2020/2045/ogl) → [tekst z ELI](data/cost-accounting-regulation.js). [Opracowania i ustawienia płac](data/cost-accounting.js) zawierają też odsyłacze do [materiałów AOTMiT](https://www.aotm.gov.pl/standard-rachunku-kosztow/wsparcie-aotmit-w-srk/faq/). Metadane wskazują datę sprawdzenia 24.07.2026. |
| Wynagrodzenia | Obiekt `HOSPITALAPP_PAYROLL` w `data/cost-accounting.js` zawiera współczynniki, odsyłacz do [ustawy](https://eli.gov.pl/eli/DU/2022/2139/ogl) i komunikatów GUS za 2024 i 2025 r. Brak automatycznej zmiany roku. |
| UD439 | [Opracowanie](data/key-change.js) z 02.08.2026 i [odnośnik do projektu](https://legislacja.gov.pl/projekt/12412802). Status prac trzeba sprawdzić w źródle. |

### Co odświeża się automatycznie

[Workflow MZ](.github/workflows/update-mz-legislation.yml) ma harmonogram raz dziennie o 04:17 UTC i opcję ręcznego uruchomienia. Skrypt przez `curl` pobiera wykaz, wybiera maksymalnie 80 aktywnych wierszy według malejącego pola „Lp.” i dołącza wcześniejsze rekordy `rcl-*`. Pozycje MZ poza tym zakresem zachowuje w historii z flagą `archived`. Rekordy znikające z bieżącego widoku nie muszą oznaczać wycofania projektu. Pole `checkedAt` opisuje czas pomyślnego sprawdzenia. `sourceAsOf` podaje datę wykazu, jeśli podaje ją MZ. „Nowe” oznacza brak wpisu w dotychczasowym zbiorze.

Przycisk „Odśwież wykaz” ponownie pobiera opublikowany JSON. Po 36 godzinach od sprawdzenia źródła aplikacja ostrzega o możliwej nieaktualności. Sam status projektu nie przesądza o wejściu przepisów w życie.

Do podglądu bez zapisu służy `python3 scripts/sync_mz_register.py --dry-run`. Wymaga programu `curl`, dostępu do sieci oraz danych strefy `Europe/Warsaw`.

Polecenia `npm run sync:legislation` i `npm run sync:legislation-register` uruchamiają ten sam skrypt i zapisują JSON. `npm run sync:cost-accounting` pobiera tekst z ELI i zapisuje plik JS. [Importer JGP](scripts/import_nfz_jgp.py) wymaga osobno zainstalowanego `openpyxl` i dwóch plików XLSX. Pierwszym argumentem jest katalog, drugim charakterystyki. Numer i daty zarządzenia są wpisane w kodzie importera. **Te operacje zmieniają pliki źródłowe.** Uruchamiaj je tylko podczas zaplanowanej aktualizacji danych.

## Architektura

Aplikacja działa w przeglądarce bez serwera aplikacyjnego. [index.html](index.html) ładuje kolejno skrypty `defer`. Najpierw powstają obiekty danych na `window`, potem kod pomocniczy i na końcu [app.js](app.js). Legislację aplikacja pobiera osobno przez `fetch` z tego samego serwera.

| Element | Odpowiedzialność |
| --- | --- |
| `data/` | Metadane, 4 części katalogu i 14 części charakterystyk JGP, pozostałe zbiory JS oraz wykaz MZ w JSON. |
| [src/core.js](src/core.js) | Wyszukiwanie i powiązania list ICD, obliczenia, ocena aktualności, przygotowanie CSV. Działa również w testach Node.js. |
| [src/legislation.js](src/legislation.js) | Wspólna kontrola formatu rejestru dla aplikacji i workera. Sprawdza daty, duplikaty oraz zachowanie identyfikatorów wcześniejszej kopii. |
| [src/storage.js](src/storage.js) | Odczyt starszych zapisów oraz zapis stanu w `localStorage` pod kluczem `hospitalapp-workspace-v2`. |
| [src/ui.js](src/ui.js), [app.js](app.js), [app.css](app.css) | Formatowanie liczb i dat, bezpieczne linki i tekst, nawigacja, widoki, zdarzenia, eksport oraz układ mobilny i wydruk. |
| [manifest.webmanifest](manifest.webmanifest), [sw.js](sw.js) | Instalacja PWA i pamięć podręczna `hospitalapp-v2.0.1`. |
| [scripts/build_public.cjs](scripts/build_public.cjs) | Usuwa i odtwarza `dist/`, kopiuje wskazane zasoby i sprawdza lokalne odwołania w HTML. Nie edytuj plików w `dist/` ręcznie. |

### Dane lokalne i tryb offline

Na iPhonie otwórz stronę w Safari i wybierz **Udostępnij → Dodaj do ekranu początkowego**. Service worker wymaga HTTPS lub adresu lokalnego, np. `localhost` albo `127.0.0.1`. Po pierwszym pełnym załadowaniu i aktywacji workera katalog i interfejs korzystają w pierwszej kolejności z pamięci podręcznej. Dla wykazu MZ worker najpierw próbuje pobrać JSON z sieci, a po błędzie używa zapisanej kopii. Widok oznacza kopię z pamięci urządzenia. Bez poprawnej kopii zgłasza błąd. Linki do serwisów źródłowych wymagają połączenia.

Cena, ulubione, porównanie, współczynniki, scenariusze, ustawienia płac, oznaczenia i notatki pozostają w profilu przeglądarki dla danego adresu i portu. Brak kont, synchronizacji między urządzeniami i przywracania stanu z CSV. Po wykryciu nowszego zapisu z innej karty aplikacja wstrzymuje zapis. Wyeksportuj wyniki przed odświeżeniem. Wyczyszczenie danych witryny może usunąć zapisy. Na współdzielonym profilu inna osoba może je odczytać.

### Wersje aplikacji i Data Hub

[package.json](package.json), plik blokady, interfejs, pamięć PWA i `productVersion` w [manifeście Data Hub](data-hub/manifest.json) wskazują `2.0.1`. Format `schemaVersion` pozostaje w wersji `1.0.0`. [Walidator](scripts/validate_data_hub.py) porównuje m.in. skrypty JGP ładowane z HTML, ich metadane, 748 kodów grup i odpowiadające im charakterystyki. Aktualność rejestru należy sprawdzać w `meta.checkedAt` samego JSON.

[Klient Data Hub](data-hub.js) obsługuje pojedynczy JSON i zbiory podzielone na paczki. Aplikacja 2.0.1 nie ładuje klienta ani manifestu. Do `dist/` nie trafiają też `data-hub/`, starszy monolityczny `data/jgp-data.js` ani profil `data/nfz-contract.js`. Trzy rekordy przetargów i pusty indeks wyników finansowych eKRS pozostają w repozytorium. W menu nie ma przetargów, umów NFZ, katalogu świadczeń poza JGP ani benchmarków. [Opis architektury z lipca](docs/architecture.md) i [Data Hub v1](docs/data-hub-v1.md) wyjaśniają wcześniejsze decyzje i plany.

## Testy i kontrola wydania

Po `npm ci` uruchom lokalnie tę samą sekwencję kontroli co w zadaniu Pages.

```bash
npm test && npm run validate:data-hub && npm run build
```

- `npm test` uruchamia najpierw `python3 -m unittest discover -s tests -p 'test_*.py'`, potem `node --test`. [Testy JS](test/app.test.js) sprawdzają logikę, dane, widoki w jsdom, zgodność starszych zapisów i odwołania do zasobów. [Testy Pythona](tests/) obejmują Data Hub, [aktywny importer MZ](tests/test_sync_mz_register.py) i starszy skrypt `sync_mz_legislation.py`. [Testy regresji](test/core-regression.test.js) sprawdzają m.in. zaokrąglenia, próg rentowności i utrzymanie zapisów.
- `npm run validate:data-hub` sprawdza źródła, ścieżki, indeksy, paczki i wybrane reguły rekordów przetargowych. Dla tej rewizji oczekuj 9 zbiorów, 3 rekordów w 2 paczkach JSON. Licznik nie obejmuje JGP ani projektów MZ.
- `npm run build` tworzy lokalnie 38 plików z listy zasobów i dodatkowo `.nojekyll`. Samo zbudowanie aplikacji niczego nie publikuje.

Dodatkowo `node scripts/audit_jgp.cjs --details` wypisuje powiązania i listy ICD do wyjaśnienia. Raport nie modyfikuje katalogu.

**Krótki test w przeglądarce** wykonaj na czystym profilu z serwerem dla `dist/`.

1. Wybierz N01, tryb „Hospitalizacja”, wpisz cenę 1,96 zł bez współczynników. Oczekiwany wynik to 4 352 × 1,96 zł = 8 529,92 zł. Przenieś go do scenariusza i sprawdź kwotę oraz opis źródła.
2. Wczytaj przykład demonstracyjny. Zmiana z 5 do 4 dni przy 1 000 hospitalizacji i 200 zł za dzień daje +200 000 zł rocznie. Zapisz wariant i odśwież stronę. Wariant powinien pozostać na liście.
3. Po aktywacji workera odłącz sieć i przeładuj stronę. Sprawdź wyszukiwanie N01 oraz datę zapisanej kopii wykazu MZ. Włącz sieć i odśwież wykaz.

Zadanie [Deploy HospitalAPP](.github/workflows/pages.yml) wysyła do GitHub Pages wyłącznie `dist/` po wypchnięciu zmian na `main`, ręcznym uruchomieniu zadania lub pomyślnym zakończeniu aktualizacji MZ. Workflow MZ może sam zapisać i wypchnąć zmianę JSON. Osobna [walidacja Data Hub](.github/workflows/validate-data-hub.yml) działa m.in. dla pull requestów zmieniających wskazane ścieżki.

## Praca z ChatGPT i Claude Code w 2027 r.

Przy rozpoczęciu sesji udostępnij bieżący stan repozytorium i wskaż wprost [AGENTS.md](AGENTS.md). Przy zmianie narzędzia przekaż identyfikator rewizji, zakres zmian, wynik testów i otwarte kwestie. Tak możesz zlecić przegląd przed aktualizacją roczną.

> Przeczytaj AGENTS.md i README.md. Sprawdź, z których plików aplikacja pobiera stawki i daty. Wskaż, co trzeba potwierdzić na 2027 r. Przy każdym wniosku podaj plik i pole. Ogranicz się do odczytu, bez synchronizacji i publikacji.
