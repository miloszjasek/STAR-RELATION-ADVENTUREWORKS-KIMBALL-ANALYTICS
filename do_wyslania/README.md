# Do wysłania na ePortal – Laboratorium 6

W tym folderze są kopie plików z repozytorium, które trzeba wysłać na ePortal (Lista 6, pkt 6).
Oryginały leżą w `docs/`, `ingestion/` i w katalogu głównym repo. **Jeśli zmieniacie oryginał, podmieńcie też kopię tutaj.**

| Co wymaga lista | Plik | Status |
|---|---|---|
| Diagram modelu wielowymiarowego (gwiazda) | `diagram_schemat_gwiazdy.png` | ⚠️ nieaktualny względem DDL, do ponownego eksportu (niżej) |
| Diagram wariantu płatka śniegu (porównanie) | `diagram_wariant_platka_sniegu.png` | ✅ zgodny z DDL |
| Skrypty tworzenia struktury bazy | `schema_clickhouse.sql` | ✅ |
| Skrypty przygotowania danych (ETL do CSV) | `parse_data.py` | ✅ |
| Skrypty ładowania danych | `load_clickhouse.py`, `requirements.txt`, `.env.example` | ✅ |
| Zapytania analityczne | `analytical_queries.sql`, `analytical_queries.md` (z opisem) | ✅ |
| Prezentacja | `prezentacja.pdf` / `.pptx` | 🔲 do dodania (Seweryn) |

Skrypty `.py` szukają plików względem własnego folderu, więc działają także uruchomione stąd
(`.env` wczytują z katalogu głównego repo, CSV zapisują do `do_wyslania/data/`, które jest w `.gitignore`).
Nie wysyłamy pliku `.env` ani wygenerowanych CSV.

## ⚠️ `diagram_schemat_gwiazdy.png` trzeba wyeksportować jeszcze raz

Obrazek gwiazdy pochodzi ze starszej wersji modelu i nie zgadza się z `schema_clickhouse.sql`. Brakuje na nim:

- `Sales`: `sales_order_detail_id`, `unit_price_discount`; `line_total` ma tam `decimal(18,4)` zamiast `decimal(18,6)`;
- `Product`: `model_name` (używane w zapytaniu Q5);
- `Salesperson`: `sales_quota`, `bonus`, `commission_pct` (`sales_quota` jest używane w Q6).

Poprawka: wkleić do [dbdiagram.io](https://dbdiagram.io) kod z `docs/star_schema.md`, sekcja 5 „Schemat gwiazdy (DBML)”,
wyeksportować PNG i podmienić ten plik (tą samą nazwą). Obrazek płatka śniegu jest aktualny.

Pełny opis modelu (mapowanie kolumn na AdventureWorks, uzasadnienie gwiazdy vs płatka) jest w `docs/star_schema.md`;
nie wysyłamy go, bo to treść na prezentację.
