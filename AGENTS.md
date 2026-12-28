# HospitalAPP · instrukcje dla ChatGPT i Claude Code

Zakres obejmuje całe repozytorium `GuzyM/szpitale`. Bieżące ustalenia i zaległości są w [audycie i planie 2027](docs/AUDYT-2027.md). Przy kolejnych zadaniach sprawdź stan bieżącej gałęzi. Pisz po polsku, zachowaj nazwy identyfikatorów z kodu.

## Rozpoczęcie sesji

1. Przeczytaj [README.md](README.md), zakres zadania i instrukcje bliższe zmienianym plikom, jeśli istnieją. Przy zmianie narzędzia wskaż drugiemu agentowi ten plik wprost. Nie zakładaj dostępu do poprzedniego czatu.
2. W lokalnym repozytorium sprawdź `git status --short --branch`, `git rev-parse --short HEAD` oraz istniejące zmiany w obszarze zadania. Przy dostępie tylko do odczytu przez GitHub ustal gałąź i SHA, następnie czytaj pliki z tej samej rewizji. Nie deklaruj znajomości niezapisanych zmian użytkownika.
3. Ustal oczekiwany efekt i przykład, po którym można go rozpoznać. Sprawdź najkrótszą ścieżkę od źródła danych przez funkcję do widoku i testu. Zachowaj cudze zmiany. Jeśli dwaj agenci pracują równocześnie, rozdziel pliki i wskaż, kto sprawdzi wynik po połączeniu.
4. Przy zadaniu dokumentacyjnym ogranicz zmiany do uzgodnionych dokumentów. Nie uruchamiaj synchronizacji, nie poprawiaj importerów, wersji ani danych przy okazji. Zgłoś rozbieżności z nazwami plików i skutkiem dla użytkownika.

## Gdzie szukać

| Zadanie | Zacznij od | Sprawdź również |
| --- | --- | --- |
| Widok lub nawigacja | `app.js` — `routes`, `renderRoute`, funkcja widoku i obsługa `data-action` | `index.html`, `src/ui.js`, `app.css`, `test/app.test.js`. Archiwum `#ud439` jest obsługiwane poza tablicą menu. |
| Wycena, scenariusz, płace, ICD | `src/core.js` — `tariff`, `combinedFactor`, `scenario`, `payroll`, `createSearch` | Dane wejściowe w `data/`, prezentacja i eksport w `app.js`. Zachowaj obliczenia niezależne od DOM, sieci i pamięci przeglądarki. |
| Zapis i odczyt | `src/storage.js` — `initial`, `save` | Inicjalizacja w `app.js`, starsze klucze, błędny JSON i brak dostępu do pamięci. |
| Legislacja | `app.js` — `loadLegislation`, `lawMatches` oraz `src/core.js` — `freshness` | `data/mz-legislation.json`, `scripts/sync_mz_register.py`, `.github/workflows/update-mz-legislation.yml`, `sw.js`. |
| Zasoby i offline | `index.html`, `scripts/build_public.cjs`, `sw.js` | `manifest.webmanifest`, `.github/workflows/pages.yml`, zawartość nowego `dist/`. |
| Data Hub | `data-hub/manifest.json`, `data-hub/sources.json`, `data-hub.js` | `scripts/validate_data_hub.py`, `tests/test_data_hub.py`, schematy, indeksy i paczki. To oddzielna część repozytorium. |

**Jak ustalić, czy funkcja jest dostępna.** Sprawdź jednocześnie, co ładuje HTML, jaki kod wywołuje widok i co trafia do `dist/`. Opisy w `docs/` dokumentują też wcześniejsze plany. Status w Data Hub ani istnienie importera nie dowodzą, że funkcja działa w PWA. W sprawdzonej wersji aplikacja omija klienta Data Hub, profil umowy NFZ i dane przetargowe.

## Zasady zmian

### Dane i obliczenia

- Oddzielaj wartości źródłowe od założeń użytkownika i przykładu demonstracyjnego. Przy przeniesieniu JGP do scenariusza zachowaj kod, tryb, zarządzenie, punkty, cenę i współczynnik. Sprawdź wynik również w eksporcie.
- Brak punktacji lub ceny nie może zamienić się w zero. Jawnie wpisana cena 0 jest dopuszczalna. Dla 1ae nie pokazuj zdublowanego trybu `ordinary`. Współczynniki muszą być dodatnie. Porównanie pomija współczynniki i obejmuje najwyżej trzy grupy.
- W scenariuszu przyjmuj dodatni całkowity wolumen i nieujemne pozostałe wartości. Gdy przychód nie pokrywa kosztu zmiennego wariantu, próg rentowności ma wartość `null`. Przy zerowym przychodzie marża jest nieokreślona. Zachowaj różnicę między liczbą uwolnionych osobodni (`freedDays`) a zmianą liczby zajętych osobodni w widoku. Te wartości mają przeciwne znaki.
- W płacach zaokrąglaj każdą podstawę po przemnożeniu przez współczynnik do groszy przed obliczeniem różnicy na etat. Nie zmieniaj danych z 2026 r. na założenia na 2027 r. bez zweryfikowanego źródła, daty obowiązywania i zadania obejmującego aktualizację.
- Do testów używaj danych syntetycznych lub publicznych próbek z repozytorium. Nie przenoś do plików, poleceń dla modeli, zrzutów ekranu ani logów danych pacjentów, pracowników, poufnych danych szpitala, kluczy i zawartości prywatnego profilu.

### Importy, wersje i zakres publikacji

- Polecenia npm z prefiksem `sync:` oraz skrypty `import_*` i `sync_*` mogą nadpisywać pliki. Nie używaj ich w roli testu. Jeśli aktualizacja danych jest zlecona, porównaj źródło, daty, liczbę rekordów, identyfikatory, braki i różnice kwot przed i po zmianie. Wyjaśnij nieoczekiwane ubytki przed przyjęciem wyniku.
- Dla JGP prześledź oba pliki `*-meta.js` oraz części ładowane w `index.html`. Importer ma wpisane na stałe numer zarządzenia i daty. Nowe arkusze same ich nie aktualizują. W wydaniu 2.0.1 katalog i manifest wskazują 748 grup. Uruchom `node scripts/audit_jgp.cjs --details` i porównaj odwołania z załącznikiem 9. Nie zgaduj znaczenia niejednoznacznych skrótów. Historyczne współczynniki mają odrębną datę weryfikacji.
- Dla MZ porównaj `meta.checkedAt`, `sourceAsOf`, `visibleAtSourceCount`, `projectCount` i faktyczne wpisy `mz-register-*` oraz `rcl-*`. Skrypt wybiera do 80 pozycji MZ i zachowuje archiwum MZ i RCL. Sprawdź [procedurę awaryjną](docs/LEGISLACJA-MZ.md). Przy weryfikacji danych bez zapisu użyj `python3 scripts/sync_mz_register.py --dry-run`.
- Wersję aplikacji sprawdzaj w `package.json`, `package-lock.json`, `index.html` i nazwie pamięci w `sw.js`. W Data Hub rozpatruj osobno `productVersion` i `schemaVersion`. Walidator wymaga schematu `1.0.0`. Zmiana numeru wydania aplikacji nie uzasadnia migracji schematu.
- Gdy zmieniasz zasób PWA, sprawdź kolejność skryptów `defer`, ścieżki względne, listę plików w skrypcie budowania oraz `APP_SHELL`. Gdy zmieniasz pliki odczytywane w pierwszej kolejności z pamięci podręcznej, zaplanuj odświeżenie workera i sprawdź ponowne otwarcie starszej instalacji. Sam nowy parametr zapytania może nie wystarczyć, bo worker używa `ignoreSearch: true`.

### Interfejs i prywatność

- Zachowaj politykę CSP i pobieranie danych z tego samego źródła. Traktuj teksty z rejestrów i notatki jako niezaufane. Używaj `textContent` lub `HospitalUI.escape`, do odsyłaczy źródłowych `HospitalUI.link` z HTTPS, do eksportu `HospitalCore.csv` z ochroną przed formułami arkusza.
- Zachowaj odczyt istniejących danych `hospitalapp-workspace-v2` i starszych kluczy. Zmiany struktury sprawdzaj na pustym, starym i uszkodzonym zapisie. Nie czyść profilu użytkownika. Przy braku zapisu zachowaj ostrzeżenie i możliwość pracy.
- Przy zmianie widoku sprawdź układ mobilny i komputerowy, obsługę klawiaturą, etykiety, pusty wynik, błędne dane i komunikat po problemach z siecią. Zachowaj polski format liczb i rozróżnienie między brakiem danych a zerem.

## Weryfikacja przed przekazaniem

W katalogu głównym użyj Node.js 22 i Pythona 3.12 jak w CI. W świeżej kopii zainstaluj zależności przez `npm ci`. Polecenie odtwarza `node_modules/`. Wykonaj odpowiednie kontrole i podaj rzeczywiste wyniki.

```bash
npm test
npm run validate:data-hub
npm run build
git diff --check
git status --short
```

- Dla dokumentacji sprawdź odsyłacze, polecenia w `package.json`, nazwy widoków i zgodność przykładów z kodem. Sprawdź też nowe pliki, których zwykły `git diff` jeszcze nie pokazuje.
- Dla zmian logiki dodaj test przypadku typowego i granicznego. Sam JS uruchomisz przez `node --test test/app.test.js`, a testy Pythona przez `python3 -m unittest discover -s tests -p 'test_*.py'`. Nie zmieniaj oczekiwań liczbowych tylko po to, aby usunąć błąd testu.
- Przy zmianie synchronizacji MZ pamiętaj, że `tests/test_sync_mz_legislation.py` sprawdza starszy skrypt RCL. Testy aktywnego importera są w `tests/test_sync_mz_register.py`. Używaj zastępczych odpowiedzi i tymczasowego pliku wyjściowego. Dla UI i workera obowiązuje wspólny kontrakt w `src/legislation.js`.
- Przy zmianie interfejsu lub cache wykonaj [test w przeglądarce opisany w README](README.md#testy-i-kontrola-wydania) na `dist/`. Testy jsdom nie potwierdzają instalacji PWA ani działania workera offline. Przy zmianie kalkulacji sprawdź też plik CSV.

## Przekazanie pracy drugiemu agentowi

Przekaż poniższe informacje w odpowiedzi lub w opisie zleconego przeglądu. Przy pracy na lokalnych zmianach dołącz różnicę lub zmienione pliki, jeśli kolejny agent nie widzi tego samego katalogu. Zaznacz, które pliki były już zmienione na początku.

```text
Repozytorium, gałąź i SHA bazowe —
Cel i kryterium odbioru —
Zmienione pliki oraz powód —
Źródło danych, okres i założenia —
Wykonane polecenia, wyniki i pominięte kontrole —
Otwarte ryzyko i następny krok —
Stan lokalny i stan publikacji —
```

Bez wyraźnego zlecenia pozostaw wynik lokalnie. Nie wypychaj zmian, nie otwieraj pull requestu i nie uruchamiaj zdalnych workflow. Wypchnięcie zmian na `main` może opublikować stronę, a ręczne uruchomienie aktualizacji MZ może zapisać zmiany w repozytorium i wywołać wdrożenie.
