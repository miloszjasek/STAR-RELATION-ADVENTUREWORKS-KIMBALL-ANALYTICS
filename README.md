# STAR-RELATION-ADVENTUREWORKS-KIMBALL-ANALYTICS

## Generowanie i ładowanie danych

1. Zainstaluj zależności: `python3 -m pip install -r requirements.txt`.
2. Skopiuj `.env.example` do `.env` i uzupełnij hasło MSSQL oraz dane ClickHouse Cloud.
3. Wygeneruj CSV z AdventureWorks2014: `python3 ingestion/parse_data.py`.
4. Załaduj CSV do ClickHouse Cloud: `python3 ingestion/load_clickhouse.py`.

Oba skrypty wczytują `.env` z katalogu głównego repozytorium. Plik `.env` jest
ignorowany przez Git; do repo należy commitować wyłącznie `.env.example`.
Loader domyślnie odmawia dodania danych do tabel, które już zawierają wiersze.
Użyj `python3 ingestion/load_clickhouse.py --replace`, aby wyczyścić tabele
przed ponownym załadowaniem.