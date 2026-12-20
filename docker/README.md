# API w Dockerze (Sprint 4)

Polecenia uruchom w Bashu, w głównym katalogu repozytorium. Potrzebujesz Dockera
i środowiska `asi-ml` z Pythonem 3.11. Jeśli masz już zainstalowane zależności
z poprzednich sprintów, wystarczy doinstalować S4.

```bash
conda env update -n asi-ml -f environment.yml --prune
conda activate asi-ml
python -m pip install -r requirements/preflight-s2.txt -r requirements/preflight-s3.txt -c constraints.txt
python -m pip install -r requirements/preflight-s4.txt -c constraints.txt
python -m pip install --no-deps -e .
pytest tests/api
```

## Model i obraz

Jeśli masz już pakiet produkcyjny z S3 w `data/06_models/production`, pomiń pobieranie.
W przeciwnym razie zaloguj się lokalnie do W&B i pobierz wersję `production` z projektu
zespołu do pustego katalogu.

```bash
wandb login
python -c "from asi_project.wandb_artifact import download_model_artifact; download_model_artifact('data/06_models/production')"
```

Pakiet powinien zawierać `metadata.json` i katalog `autogluon_model/` z plikiem
`predictor.pkl`. Podłączymy go tylko do odczytu. Dzięki temu zmiana modelu nie wymaga
ponownego budowania obrazu, a kontener nie potrzebuje dostępu do W&B.

```bash
docker build -f docker/api.Dockerfile -t asi-api:s4 .
mkdir -p data/sqlite
```

## Uruchomienie

Skopiuj `.env.example` do `.env`, jeśli jeszcze go nie masz. Ustaw własny `API_KEY`
(np. wygeneruj go poleceniem `python -c "import secrets; print(secrets.token_hex(32))"`).
W pliku zostaw tylko ustawienia API i zmień tryb na `sql`.

```dotenv
API_KEY=<wstaw-wygenerowany-klucz>
MODEL_PACKAGE_PATH=data/06_models/production
PERSISTENCE_MODE=sql
DATABASE_URL=sqlite:///data/sqlite/predictions.db
```

Katalog `data/sqlite` jest wspólny dla kontenera i skryptu uruchomionego na komputerze.
Dzięki temu obie strony widzą ten sam plik bazy. Przykład używa portu 8765 i limitu 1 GiB.

```bash
start_asi_api() {
  docker run -d --name asi-s4 --memory 1g --env-file .env -e PORT=8765 \
    -p 127.0.0.1:8765:8765 --user "$(id -u):$(id -g)" \
    --mount "type=bind,src=$PWD/data/06_models/production,dst=/app/data/06_models/production,readonly" \
    --mount "type=bind,src=$PWD/data/sqlite,dst=/app/data/sqlite" \
    asi-api:s4
}
start_asi_api
docker logs -f asi-s4
```

Po komunikacie `Application startup complete` wyjdź z podglądu logów przez Ctrl+C.
Przy zmianie portu zmień też mapowanie `-p` i adres w teście.

## Smoke test i trwałość zapisu

```bash
python scripts/smoke_api.py --base-url http://127.0.0.1:8765 --expected-persistence sql
docker stats --no-stream asi-s4
```

Sprawdź, czy w kolumnie `MEM USAGE / LIMIT` limit wynosi 1 GiB. Niektóre instalacje
Dockera bez obsługi grup kontrolnych (cgroups) ignorują `--memory`.

Skrypt sprawdza publiczne `/healthz`, tryb zapisu i odpowiedzi 401 dla braku klucza
i dla błędnego klucza. Następnie wysyła do `/predict` jeden wiersz z próbki CI bez
kolumny `class`. Sprawdza etykietę, prawdopodobieństwo i wersję modelu. W trybie
`sql` porównuje ostatni rekord przed i po żądaniu. Uruchom test bez innych klientów
wysyłających predykcje w tym samym czasie.

Żeby sprawdzić trwałość, zapamiętaj wypisane ID i odtwórz kontener w tej samej sesji.

```bash
docker stop asi-s4
docker rm asi-s4
start_asi_api
curl -fsS --retry 20 --retry-connrefused --retry-delay 1 http://127.0.0.1:8765/healthz
docker exec asi-s4 python -c "import sqlite3; print(sqlite3.connect('data/sqlite/predictions.db').execute('SELECT id, prediction, model_version FROM prediction_logs ORDER BY id DESC LIMIT 1').fetchone())"
python scripts/smoke_api.py --base-url http://127.0.0.1:8765 --expected-persistence sql
```

Pierwszy odczyt powinien pokazać poprzednie ID i wynik. Kolejny test powinien dodać
nowy rekord. Na koniec wykonaj `docker stop asi-s4` i `docker rm asi-s4`.

Jeśli uruchamiasz API z `PERSISTENCE_MODE=disabled`, użyj
`--expected-persistence disabled`. W tym trybie skrypt nie łączy się z bazą.
Klucz i adres bazy pobiera ze środowiska lub z lokalnego `.env`.
