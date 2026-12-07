# Do wysłania na ePortal – Laboratorium 6

W tym folderze są kopie plików z repozytorium, które trzeba wysłać na ePortal (Lista 6, pkt 6).
Oryginały leżą w `docs/`, `ingestion/` i w katalogu głównym repo. **Jeśli zmieniacie oryginał, podmieńcie też kopię tutaj.**

| Co wymaga lista | Plik | Status |
|---|---|---|
| Diagram modelu wielowymiarowego | `star_schema.md` (diagram Mermaid + DBML, opis tabel) | ✅ |
| Diagram jako obrazek | `star_schema.png` | 🔲 do dodania (obrazki są na grupie) |
| Skrypty tworzenia struktury bazy | `schema_clickhouse.sql` | ✅ |
| Skrypty przygotowania danych (ETL do CSV) | `parse_data.py` | ✅ |
| Skrypty ładowania danych | `load_clickhouse.py`, `requirements.txt`, `.env.example` | ✅ |
| Zapytania analityczne | `analytical_queries.sql`, `analytical_queries.md` (z opisem) | ✅ |
| Prezentacja | `prezentacja.pdf` / `.pptx` | 🔲 do dodania (Seweryn) |

Skrypty `.py` szukają plików względem własnego folderu, więc działają także uruchomione stąd
(`.env` wczytują z katalogu głównego repo, CSV zapisują do `do_wyslania/data/`, które jest w `.gitignore`).
Nie wysyłamy pliku `.env` ani wygenerowanych CSV.
