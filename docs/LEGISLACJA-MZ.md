# Legislacja MZ · kontrola i odtworzenie po awarii

Dane pochodzą z [wykazu MZ](https://www.gov.pl/web/zdrowie/wykaz-prac-legislacyjnych). [Zadanie harmonogramu](../.github/workflows/update-mz-legislation.yml) uruchamia [skrypt rejestru](../scripts/sync_mz_register.py) raz dziennie według harmonogramu 04:17 UTC. Faktyczny start może nastąpić później. Ostatnie udane sprawdzenie można odczytać z `meta.checkedAt` w [pliku danych](../data/mz-legislation.json).

## Incydent z grudnia 2026

| Dzień | Wynik GitHub Actions |
| --- | --- |
| [23.12](https://github.com/GuzyM/szpitale/actions/runs/51320510867) | 91 wpisów |
| [24.12](https://github.com/GuzyM/szpitale/actions/runs/51575000847), [25.12](https://github.com/GuzyM/szpitale/actions/runs/51777948640), [26.12](https://github.com/GuzyM/szpitale/actions/runs/51937710729), [27.12](https://github.com/GuzyM/szpitale/actions/runs/52099285413) | Cztery kontrole zakończyły się przekroczeniem czasu pobierania, curl 28. Nie wykonano zapisu. |
| [28.12](https://github.com/GuzyM/szpitale/actions/runs/52300042509) | Powrót działania. Wszystkie 91 identyfikatorów i odcisków treści zgodne z 23.12. |

Brakuje obserwacji z czterech dni. Zgodność pierwszego i ostatniego stanu nie wyklucza zmian pośrednich. Nie ma podstaw do dopisywania fikcyjnych kontroli ani przypisywania awarii konkretnemu etapowi połączenia. Dodatkowe rzeczywiste pobranie z 28.12 potwierdziło 797 wierszy CSV i datę wykazu 15.12.2026. Aplikacja zawierała 80 pozycji z okna MZ i 11 dawnych wpisów RCL.

## Po pierwszym błędzie

1. Sprawdź [ostatnie wykonania](https://github.com/GuzyM/szpitale/actions/workflows/update-mz-legislation.yml), kod zakończenia i czas kolejnych etapów. Skrypt podejmuje do trzech prób dla błędów przejściowych, z drugą próbą przez IPv4. Po niepowodzeniu pozostawia poprzedni plik. Po 36 godzinach od udanej kontroli aplikacja ostrzega o wieku kopii.
2. W świeżej kopii repozytorium z Pythonem 3.12, curl i strefą `Europe/Warsaw` wykonaj kontrolę bez zapisu.

   ```bash
   python3 -m unittest discover -s tests -p 'test_sync_mz_register.py'
   python3 scripts/sync_mz_register.py --dry-run
   git diff -- data/mz-legislation.json
   ```

3. Przy błędzie struktury porównaj nagłówki CSV, pole `registerData`, identyfikatory, datę wykazu i całkowitą liczbę wierszy. Sprawdź, czy źródło nie zwróciło strony błędu. Nie usuwaj istniejącego JSON w celu ponowienia. Skrypt wymaga poprawnej historii.
4. Przy trwałym braku dostępu pozostaw ostatni poprawny rejestr oraz zanotuj okres luki. Nie przestawiaj znacznika czasu. Gdy problem dotyczy tylko wykonawcy GitHub Actions, porównaj diagnostykę z próbą lokalną.

## Powrót działania

Po potwierdzeniu źródła i w ramach zatwierdzonej aktualizacji uruchom jedno ponowienie workflow albo wykonaj aktualizację lokalnie. Workflow może sam zapisać zmiany na GitHubie i wywołać wdrożenie. Wariant lokalny umożliwia kontrolę przed wysłaniem.

```bash
npm run sync:legislation
git diff --stat -- data/mz-legislation.json
git diff -- data/mz-legislation.json
npm test && npm run validate:data-hub && npm run build
```

Sprawdź, czy liczba pozycji w oknie nie przekracza 80 i czy wszystkie wcześniejsze identyfikatory pozostały w zbiorze. Starsze wpisy MZ otrzymują `archived: true`. Wpisy RCL są historią. Zmiana treści pod tym samym identyfikatorem aktualizuje rekord. Wcześniejsze treści pozostają w historii Git, o ile zarejestrowano je w osobnych commitach.

**Uzupełnianie luk.** Odtwarzaj jedynie wersje potwierdzone datowanym dokumentem źródłowym lub wcześniejszym zapisem Git. Porównaj je chronologicznie w oddzielnej kopii. Uzgodnij rozbieżności po identyfikatorze i `sourceFingerprint`. Bieżące pobranie nie odtworzy automatycznie projektów, które pojawiły się i zniknęły między kontrolami.

## Wycofanie zmiany

Zidentyfikuj ostatni sprawdzony commit i przyczynę błędu. W osobnej gałęzi odtwórz tylko wadliwe pliki lub użyj `git revert` na kontrolowanej zmianie. Zachowaj nowsze prawidłowe wpisy i historię. Po zmianie plików statycznych zadbaj o nową wersję pamięci workera oraz zgodność wersji sprawdzaną przez walidator. Przed ponowną publikacją wykonaj pełne testy, porównaj JSON i sprawdź zachowanie wcześniej zainstalowanej PWA.
