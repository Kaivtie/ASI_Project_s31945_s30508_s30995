# ADR-3: Konfiguracja API i zapis predykcji

- **Status:** proponowany
- **Sprint:** S4
- **Autor:** Ewelina Paczkowska
- **Recenzent:** Kasia

## Kontekst

W Sprincie 4 aplikacja FastAPI wymaga konfiguracji klucza API, ścieżki do pakietu modelu oraz sposobu zapisywania predykcji.

Zgodnie z wymaganiami projektu zapis musi działać lokalnie z SQLite i umożliwiać wyłączenie bazy danych. W Sprincie 5 rozwiązanie powinno być możliwe do rozszerzenia o PostgreSQL.

Nie wolno umieszczać prawdziwych kluczy API ani sekretów w repozytorium i logach.

## Rozważone opcje

1. **Zmienne środowiskowe i `pydantic-settings`** — centralna konfiguracja aplikacji.
2. **Bezpośredni odczyt przez `os.environ`** — konfiguracja rozproszona po kodzie.
3. **SQLAlchemy z SQLite** — lokalny zapis predykcji z możliwością późniejszej zmiany bazy danych.
4. **Brak zapisu (`disabled`)** — wykonywanie predykcji bez połączenia z bazą.

## Decyzja

Wybieramy `pydantic-settings` do konfiguracji oraz SQLAlchemy do zapisywania predykcji w SQLite. Aplikacja umożliwia również wyłączenie zapisu.

| Wielkość | Wartość | Skąd pochodzi |
|---|---|---|
| Liczba trybów zapisu | 2 | Konfiguracja API (`sql` i `disabled`) |
| Liczba pól odpowiedzi predykcji | 3 | `src/asi_project/api/schemas.py` |
| Liczba testów zapisu predykcji | 2 | `tests/api/test_persistence.py` |
| Wynik testów API przed dokumentacją | 7 passed | Lokalne uruchomienie pytest |

Dane predykcji zapisujemy z datą, przewidywaną klasą i wersją modelu. Logi aplikacji mają format JSON i nie zawierają kluczy API ani danych wejściowych użytkownika.

## Odrzucone alternatywy

- **Bezpośrednie używanie `os.environ` w różnych modułach:** utrudnia utrzymanie i testowanie konfiguracji.
- **Zapisywanie predykcji zawsze:** uniemożliwiłoby uruchomienie API bez bazy danych.
- **Zapisywanie sekretów w logach:** stwarza ryzyko ujawnienia kluczy API.

## Konsekwencje

Konfiguracja API znajduje się w jednym miejscu, a zapis predykcji można włączyć lub wyłączyć.

SQLAlchemy umożliwi w Sprincie 5 podłączenie PostgreSQL bez konieczności przebudowy całej warstwy zapisu.

Rozwiązanie wymaga testów obu trybów oraz ochrony sekretów przed pojawieniem się w logach.

## Historia

| Data | Zmiana |
|---|---|
| 2026-12-17 | Utworzenie szkicu ADR-3 dla Sprintu 4 |
