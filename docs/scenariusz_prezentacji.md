# Laboratorium 6 – Scenariusz prezentacji (ClickHouse)

Powiązane: [star_schema.md](star_schema.md) | [analytical_queries.md](analytical_queries.md) | [analytical_queries.sql](../analytical_queries.sql) | [schema_clickhouse.sql](../ingestion/schema_clickhouse.sql)

**Cel: ok. 12 minut** (zapas do 15 na pytania i przełączanie okien). **Grupa: 4 osoby.**  
Wymóg z listy: pokazujemy **działające rozwiązanie na żywo** (same zrzuty ekranu nie wystarczą) + mocne/słabe strony + czego się dowiedzieliśmy.

> **Legenda**
> - 🎤 – tekst do powiedzenia (transkrypt, można mówić własnymi słowami)
> - 🖥️ – co jest na slajdzie / co pokazujemy na ekranie
> - 🔲 **DO UZUPEŁNIENIA** – wymaga Waszych danych/doświadczeń, których nie ma w repo

---

## Status blokerów (przeczytać przed próbą generalną)

| # | Sprawa | Status |
|---|---|---|
| B1 | Dane w ClickHouse | ✅ Załadowane. |
| B2 | Loader dzielił DDL po `;` także w komentarzach | ✅ Naprawione przez kolegę (commit „fix”, scalony do `main` w PR #1). Sprawdzone: z pliku DDL wychodzi 7 poprawnych instrukcji. |
| B3 | **Sprawdzenie danych w ClickHouse** | 🔲 **Miłosz.** Do zrobienia: uruchomić zapytania kontrolne z sekcji 2.4 i porównać z liczbami z AdventureWorks. Liczby w scenariuszu policzyłem z CSV, więc też je potwierdzić. |
| B4 | Diagramy jako obrazki | ✅ Wysłane na grupie. |
| B5 | Opis Q6 obiecywał „realizację planu” | ✅ Poprawione i wypchnięte na `main` (commit `95f4c79`). |
| B6 | Power BI nietestowany | ✅ Wystarczy dokumentacja, mówimy „według dokumentacji”. |
| B7 | Porównanie Q2 z SQL Server | 🔲 **Miłosz** robi pomiary i przekazuje je Michałowi, **Michał** wpisuje liczby do tabeli. Zapytanie T-SQL i sposób pomiaru są w sekcji 4.1. |

---

## Podział ról i czasu

| Czas | Część | Osoba | Zadanie z listy |
|---|---|---|---|
| 0:00 – 0:20 | Otwarcie | Seweryn | – |
| 0:20 – 3:20 | **Cz. 1. Czym jest ClickHouse** | Seweryn | Zadanie 1 |
| 3:20 – 6:30 | **Cz. 2. Model wielowymiarowy + krótko o danych** | Piotr | Zadanie 2 (+ skrót Zadania 3) |
| 6:30 – 9:30 | **Cz. 3. Zapytania analityczne: 5 na slajdach + Q2 na żywo** | Miłosz | Zadanie 4 |
| 9:30 – 12:30 | **Cz. 4. Porównanie z SQL Server, ocena i podsumowanie** | Michał | Zadanie 5 |

> Wskazówka: tempo mówienia to ok. 120–130 słów na minutę. Lista 6 nie podaje długości prezentacji, więc celujemy w ok. 12,5 minuty i zostawiamy zapas.
> Porównanie z oryginalnym AdventureWorks lista umieszcza w Zadaniu 5, dlatego robi je Michał, zaraz po Q2 na żywo.
> Przed startem: ClickHouse Cloud **otwarty i zalogowany** z Q2 wklejonym w SQL Console, slajd z porównaniem gotowy (pomiary robimy na próbie, a nie na żywo).

---

## Kto co musi jeszcze zrobić

### Seweryn – Otwarcie + Cz. 1 (ClickHouse) + **cała prezentacja**
- ✅ Treść jego części gotowa. Przećwiczyć czas (ok. 3 min).
- **Zrobić slajdy dla wszystkich części** według opisów 🖥️ w scenariuszu. Materiały od innych:
  - diagramy gwiazdy i płatka śniegu: obrazki z grupy (Cz. 2);
  - zrzuty wyników Q1, Q3, Q4, Q5, Q6: od Miłosza (Cz. 3);
  - liczby do tabeli porównania: od Michała, gdy dostanie pomiary od Miłosza (Cz. 4.1).

### Piotr – Cz. 2 (model)
- ✅ Treść i diagramy gotowe.
- ⏳ Czeka na Miłosza (B3): zdanie w 2.4, że liczby w ClickHouse zgadzają się z AdventureWorks, mówimy dopiero po jego potwierdzeniu.

### Miłosz – Cz. 3 (zapytania) + sprawdzenie danych + pomiary
1. ✅ **B3 – sprawdzenie danych.** Uruchomić w ClickHouse zapytania kontrolne z sekcji 2.4. Oczekiwane wyniki: `121317` wierszy, `31465` zamówień, `274914` sztuk, suma `109846381.399888`, a każde zapytanie `LEFT ANTI JOIN` zwraca `0`. **Dać znać Piotrowi**, czy wszystko się zgadza.
2. ✅ **Wyniki Q1–Q6.** Uruchomić wszystkie 6 zapytań w ClickHouse i porównać z liczbami w Cz. 3 (policzone z CSV). O każdej różnicy dać znać Piotrowi. Zrobić zrzuty wyników Q1, Q3, Q4, Q5, Q6 i **przekazać Sewerynowi** na slajdy.
3. ✅**Q2 na żywo.** Przygotować SQL Console z wklejonym Q2 i przećwiczyć pokaz.
4. ✅**Pomiary do porównania (B7), według instrukcji w 4.1:**
   - ClickHouse: Q2 uruchomić 3 razy i z `system.query_log` wziąć środkowe `query_duration_ms` oraz `read_bytes`;
   - SQL Server: Q2 w T-SQL z sekcji 4.1 uruchomić 3 razy, wziąć środkowy `elapsed time` i zsumować `logical reads` (× 8 KB);
   - sprawdzić, że T-SQL daje **ten sam wynik** co ClickHouse (zapytanie nie było jeszcze uruchamiane);
   - **przekazać liczby Michałowi.**

### Michał – Cz. 4 (porównanie, ocena, wnioski)
- ✅ Ocena i wnioski gotowe.
- ⏳ Czeka na pomiary od Miłosza: wpisać je do tabeli w 4.1 i w miejsca *(…)* w transkrypcie, potem **przekazać tabelę Sewerynowi** na slajd porównania.

---

## Otwarcie (0:00 – 0:20) – Seweryn

🖥️ Slajd tytułowy: „ClickHouse – analityczna baza danych na przykładzie AdventureWorks”, skład grupy.

🎤 Dzień dobry. Nasza grupa zajmowała się ClickHouse'em. Powiemy, czym jest to narzędzie, pokażemy model gwiazdy zbudowany na AdventureWorks, uruchomimy na nim kilka zapytań i na koniec ocenimy, do czego się nadaje.

---

## Cz. 1. Charakterystyka ClickHouse (0:20 – 3:20) – Seweryn

### 1.1 Przeznaczenie i zastosowania (~30 s)

🖥️ Slajd: logo, „kolumnowy system bazodanowy (DBMS) do OLAP, open source”, przykładowe zastosowania.

🎤 ClickHouse to kolumnowy system zarządzania bazą danych (DBMS) do analityki, czyli do szybkich zapytań agregujących na dużych zbiorach. Powstał w Yandexie do analityki ruchu na stronach i jest open source. Typowe zastosowania to dashboardy, analityka w czasie rzeczywistym, logi i dane z kliknięć, czyli sytuacje, w których mamy miliony lub miliardy wierszy i chcemy je szybko sumować i grupować.

### 1.2 Architektura i rodzaj przetwarzania (~70 s)

🖥️ Slajd: rysunek „wierszowo vs kolumnowo” + punkty: kolumny, kompresja, MergeTree, indeks rzadki, OLAP.

🎤 Najważniejsze jest **składowanie kolumnowe**. Każda kolumna leży na dysku osobno. Jeśli zapytanie potrzebuje trzech kolumn z dwunastu, ClickHouse czyta tylko te trzy. Podobne wartości w kolumnie dobrze się kompresują.

🎤 Tabele działają na silniku **MergeTree**. Dane są dopisywane w porcjach, które ClickHouse w tle scala ze sobą. Przy tworzeniu tabeli podajemy `ORDER BY`. To fizyczny porządek danych i podstawa **indeksu rzadkiego**, który pozwala pomijać całe bloki danych. Ważne: **klucz główny nie wymusza unikalności**, a **kluczy obcych w ogóle nie ma**. Wrócimy do tego przy modelu.

🎤 To czyste **OLAP**: mało zapytań, ale każde czyta i agreguje dużo danych. Nie nadaje się do OLTP. `UPDATE` i `DELETE` to ciężkie operacje wykonywane w tle. Dlatego AdventureWorks w SQL Server zostaje bazą transakcyjną, a do ClickHouse ładujemy kopię danych przygotowaną pod analizę.

### 1.3 Wersje i koszty (~55 s)

🖥️ Slajd: trzy punkty – open source / nasz trial / przykład Basic.

🎤 Sam ClickHouse jest **darmowy i open source**. Jeśli postawimy go lokalnie, np. w Dockerze, **nie płacimy nic**, jedynie za własny sprzęt. My użyliśmy **ClickHouse Cloud na 30-dniowym trialu**. Dostaje się 300 dolarów kredytu, za które można postawić usługę, załadować dane i uruchamiać zapytania. Przy naszych 9 MB danych to aż nadto: według stawki planu Basic 300 dolarów to ok. **1 300 godzin pracy serwera**, a miesiąc ma ok. 730 godzin. Stałego darmowego planu w chmurze nie ma.

🎤 Gdybyśmy chcieli zostać po trialu, wystarczy najtańszy plan **Basic**: jeden serwer z 8 GB RAM, do 1 TB danych. Płaci się za godziny pracy (ok. **0,22 USD/h**) i za miejsce (ok. **25 USD za 1 TB miesięcznie**). Przykład: **dashboard sprzedaży używany w godzinach pracy**, 8 godzin dziennie przez 22 dni, to ok. 176 godzin, czyli **ok. 40 USD miesięcznie**. Gdy nikt nie pyta, usługa sama się usypia i nie płacimy. Gdyby działała całą dobę, wyszłoby ok. **160 USD miesięcznie**. Miejsce na nasze dane kosztuje praktycznie zero.

🎤 Koszt zależy więc głównie od tego, **jak długo usługa pracuje**, a nie od liczby zapytań. Częste zapytania nie dają jej się uśpić, więc pośrednio podnoszą rachunek. W planie Basic serwer ma stały rozmiar. W wyższym planie Scale przy dużym obciążeniu chmura sama dokłada mocy, więc wtedy intensywność zapytań wpływa na koszt bezpośrednio.

*(stawki orientacyjne z cennika, zależą od regionu i dostawcy chmury; rachunek: 176 h × 0,2181 USD ≈ 38 USD; 730 h × 0,2181 USD ≈ 159 USD)*

### 1.4 Zalety i wady (~20 s)

🖥️ Slajd: dwie kolumny.

| ✅ Zalety | ❌ Wady |
|---|---|
| Bardzo szybkie agregacje na dużych danych | Brak wymuszania kluczy obcych i unikalności |
| Wysoka kompresja | Kosztowne `UPDATE`/`DELETE`, nie do OLTP |
| SQL z funkcjami okna + przydatne funkcje własne | Własny dialekt SQL do nauczenia |
| Open source, szybki start w chmurze | W chmurze brak stałego darmowego planu |

🎤 W skrócie: ClickHouse jest bardzo szybki przy czytaniu i agregowaniu, ale o spójność danych musimy zadbać sami.

---

## Cz. 2. Projekt modelu wielowymiarowego (3:20 – 6:30) – Piotr

### 2.1 Proces i ziarnistość (~45 s)

🖥️ Slajd: proces biznesowy i ziarnistość (1 wiersz = 1 pozycja zamówienia).

🎤 **Proces biznesowy** to sprzedaż, czyli tabele `SalesOrderHeader` i `SalesOrderDetail`. **Ziarnistość**: jeden wiersz tabeli faktów to **jedna pozycja zamówienia**. Dzięki temu do każdego wiersza można przypisać produkt, a z pozycji zawsze łatwo zsumować dane do poziomu całego zamówienia.

🎤 Na tej ziarnistości **celowo nie sumujemy `TotalDue`**. To kwota całego zamówienia, więc przy kilku pozycjach zsumowalibyśmy ją kilka razy. Główną miarą jest `line_total`, czyli wartość pozycji.

### 2.2 Schemat gwiazdy (~75 s)

🖥️ Slajd: **diagram gwiazdy** (obrazek z grupy). Atrybutów nie czytamy, są widoczne na diagramie.

🎤 W środku jest tabela faktów **`Sales`**: 121 tysięcy wierszy. Ma klucze do wymiarów, numer zamówienia i flagę „online” jako tzw. wymiary zdegenerowane, a także miary: liczbę sztuk i wartość pozycji. Cena jednostkowa i rabat też są w tabeli, ale ich nie sumujemy, bo rabat to ułamek.

🎤 Dookoła jest **pięć wymiarów**:
- **`Calendar`**: wymiar daty wygenerowany skryptem, z rokiem, kwartałem, miesiącem i dniem tygodnia.
- **`Product`**: produkt razem z podkategorią, kategorią, modelem i **przedziałem cenowym**. Progi przedziałów są te same co w zadaniu z `CASE` na **Liście III**, tylko liczymy je raz, przy ładowaniu danych.
- **`Customer`**: klienci indywidualni i sklepy w jednej tabeli.
- **`Territory`**: terytorium, kraj i grupa regionów.
- **`Salesperson`**: handlowcy plus **techniczny wiersz z kluczem 0** dla zamówień internetowych, żeby w faktach nie było `NULL`-i.

🎤 Każdy wymiar ma **klucz zastępczy**, nadany przez nas, niezależny od identyfikatora z SQL Server.

### 2.3 Płatek śniegu i dlaczego wybraliśmy gwiazdę (~40 s)

🖥️ Slajd: **diagram płatka śniegu** (obrazek z grupy) – `Product → ProductModel`.

🎤 W wariancie płatka śniegu wydzieliliśmy model produktu do osobnej tabeli `ProductModel`. **Wybraliśmy gwiazdę**: przy analizie według modelu jest jeden JOIN zamiast dwóch, taki model lepiej współpracuje z Power BI, a powtarzanie nazwy modelu prawie nic nie kosztuje, bo ClickHouse kompresuje takie kolumny słownikowo (`LowCardinality`).

### 2.4 Relacje bez kluczy obcych + jak przygotowaliśmy dane (~50 s)

🖥️ Ekran: ClickHouse Cloud → lista tabel / fragment DDL `Sales`, potem zapytanie kontrolne.

🎤 ClickHouse nie ma kluczy obcych, więc relacje istnieją tylko w modelu i **sprawdzamy je zapytaniem**: szukamy wierszy faktów bez pasującego wymiaru. Wynik to zero.

🎤 Dane wyciągnęliśmy z SQL Server skryptem w Pythonie. Skrypt czyści teksty, nadaje klucze zastępcze, generuje kalendarz i zapisuje pliki CSV, które ładujemy do ClickHouse. Liczba wierszy i suma sprzedaży, **109,8 mln**, zgadzają się z oryginalnym AdventureWorks.

🔲 **B3:** Dane są już w ClickHouse, ale dwa ostatnie zdania mówimy **dopiero po uruchomieniu poniższych zapytań i sprawdzeniu, że wyniki się zgadzają** (jedno z nich warto pokazać na żywo):

```sql
-- liczba wierszy i sumy (porównać z: 121317 / 31465 / 274914 / 109846381.399888)
SELECT count(), uniqExact(sales_order_id), sum(order_qty), sum(line_total)
FROM adventureworks_olap.Sales;

-- "sieroty" – oczekiwane 0 (LEFT ANTI JOIN, bo w ClickHouse LEFT JOIN bez dopasowania daje 0 zamiast NULL)
SELECT count() FROM adventureworks_olap.Sales s LEFT ANTI JOIN adventureworks_olap.Product  p ON s.product_key  = p.product_key;
SELECT count() FROM adventureworks_olap.Sales s LEFT ANTI JOIN adventureworks_olap.Customer c ON s.customer_key = c.customer_key;
SELECT count() FROM adventureworks_olap.Sales s LEFT ANTI JOIN adventureworks_olap.Calendar d ON s.date_key     = d.date_key;
SELECT count() FROM adventureworks_olap.Sales s LEFT ANTI JOIN adventureworks_olap.Territory t ON s.territory_key = t.territory_key;
SELECT count() FROM adventureworks_olap.Sales s LEFT ANTI JOIN adventureworks_olap.Salesperson sp ON s.salesperson_key = sp.salesperson_key;
```

---

## Cz. 3. Zapytania analityczne (6:30 – 9:30) – Miłosz

🔲 **B3:** Liczby poniżej policzyłem z plików CSV. Przed prezentacją potwierdzić je wynikami tych samych zapytań w ClickHouse.

**Plan części:** 5 zapytań na slajdach (po ~20 s: pytanie → fragment wyniku → jeden wniosek), potem **Q2 na żywo** w ClickHouse Cloud. Zaraz po Q2 Michał porównuje to samo zapytanie z SQL Server (Cz. 4.1), więc przejście jest płynne.

🖥️ Slajdy: jeden slajd na zapytanie, **bez napisów „nawiązanie: Lista …”** (na slajdzie wyglądają nieprofesjonalnie; nawiązania niżej są tylko dla mówiącego, na wypadek pytania). Wyniki jako zrzut tabeli **z ClickHouse**, a nie z CSV.

🎤 *(wstęp, ~10 s)* Przygotowaliśmy sześć zapytań analitycznych. Pięć pokażę na slajdach, a jedno uruchomię na żywo. Prawie każde wraca do zadania z poprzednich list.

### Q1. Sprzedaż w czasie: online vs offline (~20 s) – slajd
**Nawiązanie (nie na slajd):** Lista II, zad. 2 i 4C; Lista III, zad. 1.2.

🎤 Sprzedaż według roku i kanału. Najlepszy był **2013 rok, ok. 43,6 mln** (2011 i 2014 nie są w danych pełnymi latami). Kanał offline, czyli sklepy, to mało, ale duże zamówienia, średnio ok. **20 tys.** Online to wiele małych, od 2013 średnio ok. **750**, bo przez internet zaczęto sprzedawać tanie akcesoria i odzież.

### Q3. Top 10 klientów (~20 s) – slajd
**Nawiązanie (nie na slajd):** Lista III, zad. 1.3–1.4 (najlepsi klienci, z nazwą).

🎤 Cała dziesiątka najlepszych klientów to **sklepy**, zwykle po 12 zamówień. Sklepy dają ok. **73% przychodu**. Na liście III do nazwy klienta potrzebne były złączenia z `Person` i `Store`, a tu nazwa jest gotowa w wymiarze `Customer`.

### Q4. Regiony + udział w grupie (~20 s) – slajd
**Nawiązanie (nie na slajd):** Lista II, zad. 4B.

🎤 **Ameryka Północna to ok. 72%** sprzedaży, największe terytorium to **Southwest, ok. 24 mln**. Udział w grupie liczy funkcja okna `OVER (PARTITION BY territory_group)`. Na liście II wychodziło ok. 123 mln, bo sumowaliśmy `TotalDue` z podatkiem i transportem. Tu jest ok. 110 mln z `line_total`: **inna miara, a nie błąd**.

### Q5. Ranking Top 3 produktów w kategorii (~20 s) – slajd
**Nawiązanie (nie na slajd):** Lista V, zad. 1.1 (ranking w ramach kategorii).

🎤 Ranking robi `dense_rank() OVER (PARTITION BY kategoria ORDER BY przychód DESC)`. Na liście V ranking był według ceny, tu jest według faktycznej sprzedaży. W rowerach prowadzi **Mountain-200 Black (ok. 4,4 mln)**, w komponentach ramy **HL Mountain Frame**.

### Q6. Ranking handlowców (~20 s) – slajd
**Nawiązanie (nie na slajd):** Lista V (funkcje okna `rank() OVER`).

🎤 Ranking handlowców według przychodu, dzięki technicznemu kluczowi 0 łatwo pomijamy zamówienia online. Prowadzi **Linda Mitchell, ok. 10,4 mln** z ponad 400 zamówień.

Uwaga: mówimy tylko o rankingu. Zapytanie nie liczy „realizacji planu” (opis w pliku jest już poprawiony).

### Q2. Kategorie × przedziały cenowe – **NA ŻYWO** w ClickHouse Cloud (~60 s)
**Nawiązanie (nie na slajd):** Lista II, zad. 4A (sprzedaż według kategorii, 3 JOIN-y); Lista III, zad. 3 (`CASE` z przedziałami cenowymi + `PIVOT`).

🖥️ Ekran: ClickHouse Cloud → SQL Console, zapytanie Q2 już wklejone. Uruchamiamy i pokazujemy kursorem: (1) jeden `JOIN`, (2) `sum(...) OVER ()`, (3) wynik, (4) **statystyki pod wynikiem**: czas, liczbę przeczytanych wierszy i bajtów. Statystyki przydadzą się Michałowi do porównania.

🎤 To zapytanie uruchomię na żywo. Pytanie: które kategorie i przedziały cenowe dają najwięcej sprzedaży i zysku. Jest tu tylko **jeden JOIN**, z wymiarem produktu, a przedział cenowy jest już gotowy w wymiarze. Udział procentowy liczy funkcja okna. *(uruchom)* Wynik: **rowery to 86% sprzedaży**, a same drogie rowery to **81%**. Ich szacowana marża to tylko ok. **9%**, podczas gdy akcesoria z przedziału „Regular” mają ok. **50%**. Zysk jest szacowany, bo liczymy go z bieżącego kosztu produktu. Pod wynikiem widać, że zapytanie wykonało się w *(…)* ms i przeczytało *(…)* wierszy i *(…)* MB danych. Teraz zobaczmy, jak to samo wygląda w oryginalnym AdventureWorks.

🔲 **DO UZUPEŁNIENIA (na próbie):** czas, wiersze i bajty z ClickHouse dla Q2 (te same liczby trafią do tabeli w 4.1).

---

## Cz. 4. Porównanie, ocena i podsumowanie (9:30 – 12:30) – Michał

### 4.1 To samo zapytanie w ClickHouse i w SQL Server (~90 s)

🔲 **DO UZUPEŁNIENIA (B7):** pomiary z obu baz (zapytanie T-SQL jest poniżej, sposób pomiaru też).

🖥️ Slajd: dwa zapytania obok siebie (ClickHouse vs T-SQL), pod spodem tabela:

| | AdventureWorks (SQL Server, OLTP) | Gwiazda (ClickHouse, OLAP) |
|---|---|---|
| Liczba JOIN-ów | 3 (Detail → Product → Subcategory → Category) | 1 (Sales → Product) |
| Przedział cenowy | `CASE` w zapytaniu (i drugi raz w `GROUP BY`) | gotowa kolumna w wymiarze |
| Długość zapytania | 25 linii | 11 linii |
| Przeczytane dane | 🔲 MB (`logical reads` × 8 KB) | 🔲 MB (`read_bytes`) |
| Czas po stronie serwera (mediana z 3) | 🔲 ms | 🔲 ms |

#### Q2 w T-SQL (oryginalny AdventureWorks2014)

```sql
SET STATISTICS IO, TIME ON;

SELECT
    pc.Name AS kategoria,
    CASE
        WHEN p.ListPrice < 20.00  THEN 'Inexpensive'
        WHEN p.ListPrice <= 75.00  THEN 'Regular'
        WHEN p.ListPrice <= 750.00 THEN 'High'
        ELSE 'Expensive'
    END AS polka_cenowa,
    SUM(sod.OrderQty) AS sprzedane_sztuki,
    ROUND(SUM(sod.LineTotal), 2) AS przychod,
    ROUND(SUM(sod.LineTotal - p.StandardCost * sod.OrderQty), 2) AS szacowany_zysk_brutto,
    ROUND(SUM(sod.LineTotal) * 100.0 / SUM(SUM(sod.LineTotal)) OVER (), 2) AS udzial_procentowy
FROM Sales.SalesOrderDetail AS sod
INNER JOIN Production.Product AS p ON sod.ProductID = p.ProductID
INNER JOIN Production.ProductSubcategory AS psc ON p.ProductSubcategoryID = psc.ProductSubcategoryID
INNER JOIN Production.ProductCategory AS pc ON psc.ProductCategoryID = pc.ProductCategoryID
GROUP BY
    pc.Name,
    CASE
        WHEN p.ListPrice < 20.00  THEN 'Inexpensive'
        WHEN p.ListPrice <= 75.00  THEN 'Regular'
        WHEN p.ListPrice <= 750.00 THEN 'High'
        ELSE 'Expensive'
    END
ORDER BY kategoria ASC, przychod DESC;
```

- Progi `CASE` są te same co w skrypcie ETL (i na liście III), a `StandardCost` jest ten sam co w wymiarze `Product`, więc **wynik musi być identyczny jak w ClickHouse**. Ten sam wynik w obu bazach to przy okazji dowód, że dane załadowały się poprawnie.
- `INNER JOIN` z podkategorią jest bezpieczny: walidacja pokazała, że wszystkie sprzedane produkty mają podkategorię.
- Nie uruchamiałem tego zapytania (kontener SQL Server był wyłączony). Kontrolnie, z plików CSV powinno wyjść **11 wierszy**, m.in.: `Bikes / Expensive` → 76 118 szt., 89 126 853,xx przychodu, 81,14%; `Components / High` → 31 854 szt.; `Accessories / Inexpensive` → 25 825 szt.

#### Jak zmierzyć uczciwie (chmura vs lokalnie)

Czas „od kliknięcia do wyniku” **nie nadaje się** do porównania: ClickHouse jest w chmurze (dochodzi sieć i przeglądarka), SQL Server lokalnie, a do tego to zupełnie inny sprzęt. Dlatego mierzymy rzeczy, które od tego nie zależą albo zależą mniej:

1. **Struktura zapytania (najważniejsze, niezależne od sprzętu):** liczba JOIN-ów, długość, czy trzeba powtarzać `CASE`. To jest główne kryterium porównania na liście.
2. **Ilość przeczytanych danych (niezależna od sprzętu):** pokazuje różnicę między bazą wierszową a kolumnową.
   - SQL Server: w zakładce *Messages* zsumować `logical reads` ze wszystkich tabel i pomnożyć przez 8 KB. To strony z **całymi wierszami**.
   - ClickHouse: `read_bytes` z zapytania poniżej. To bajty **tylko potrzebnych kolumn**.
3. **Czas po stronie serwera, bez sieci (zależy od sprzętu, więc tylko dodatkowo):**
   - SQL Server: `elapsed time` z `SQL Server Execution Times` w *Messages* (czas pracy serwera).
   - ClickHouse: `query_duration_ms` z `system.query_log` (czas pracy serwera, bez sieci i przeglądarki).
   - Każde zapytanie uruchomić 3 razy i wziąć środkowy wynik (pierwsze uruchomienie bywa wolniejsze, bo dane nie są jeszcze w pamięci).

```sql
-- ClickHouse: statystyki ostatnich uruchomień Q2 (czas serwera, przeczytane dane, pamięć)
SELECT event_time, query_duration_ms, read_rows,
       formatReadableSize(read_bytes) AS przeczytane, formatReadableSize(memory_usage) AS pamiec
FROM system.query_log
WHERE type = 'QueryFinish' AND query ILIKE '%price_category%' AND query NOT ILIKE '%query_log%'
ORDER BY event_time DESC
LIMIT 3;
```

> Jeśli chcecie porównać też czas „na tym samym sprzęcie”: ClickHouse można postawić lokalnie w Dockerze (obraz `clickhouse/clickhouse-server`) na tym samym laptopie co SQL Server, załadować te same CSV i zmierzyć oba lokalnie. To opcja, nie wymóg, bo lista traktuje czas jako dodatkowy element.

🎤 Po lewej to samo pytanie w oryginalnym AdventureWorks: **trzy JOIN-y**, żeby z pozycji zamówienia dojść do kategorii, i `CASE` z przedziałami cenowymi, który w T-SQL trzeba jeszcze powtórzyć w `GROUP BY`. Po prawej nasza wersja: **jeden JOIN**, a przedział cenowy jest gotowy. Zapytanie jest ponad dwa razy krótsze, a wynik w obu bazach jest identyczny.

🎤 Druga różnica to ilość przeczytanych danych. SQL Server czyta strony z **całymi wierszami**, czyli *(…)* MB. ClickHouse czyta **tylko potrzebne kolumny**, czyli *(…)* MB. Czas porównujemy po stronie serwera, żeby nie liczyć sieci: *(…)* ms w SQL Server i *(…)* ms w ClickHouse. Uczciwie: przy 121 tysiącach wierszy obie bazy mieszczą się w milisekundach, a bazy działają na innym sprzęcie. Przewaga ClickHouse'a wychodzi przy milionach i miliardach wierszy.

> Gdyby pomiar w SQL Server wyszedł szybszy niż w ClickHouse, **mówimy to wprost** i tłumaczymy powyższym zdaniem. To jest wniosek, który prowadząca chce usłyszeć, a nie porażka.

### 4.2 Ocena według kryteriów z listy (~60 s)

🖥️ Slajd: 5 kryteriów, przy każdym jedno zdanie.

🎤
- **Konfiguracja i obsługa:** usługa w chmurze w kilka minut, SQL w przeglądarce, nic nie trzeba instalować. Mając przygotowane pliki CSV w układzie gwiazdy, import przebiegł bez problemów.
- **Praca z danymi:** standardowy SQL, działają funkcje okna, zapytania wykonują się praktycznie natychmiast.
- **Ograniczenia:** brak kluczy obcych, więc spójność sprawdzamy sami. Kosztowne modyfikacje pojedynczych wierszy. Inny dialekt niż T-SQL.
- **Integracja z BI:** jest oficjalny konektor ClickHouse w Power BI, a model gwiazdy to dokładnie to, czego Power BI oczekuje. Mówimy „według dokumentacji”, bo sami tego nie testowaliśmy.
- **Przydatność:** świetny jako warstwa analityczna przy dużych danych. Przy bazie wielkości AdventureWorks to wręcz za duże narzędzie. Nie zastąpi bazy transakcyjnej, tylko ją uzupełnia.

### 4.3 Wnioski (~20 s)

🎤 Wnioski: w bazie kolumnowej model gwiazdy naprawdę upraszcza zapytania. W ClickHouse to my odpowiadamy za spójność danych, więc walidacja musi być częścią ładowania. A ziarnistość trzeba ustalić na samym początku, bo od niej zależy, czy miary da się poprawnie sumować. Dziękujemy, chętnie odpowiemy na pytania.

---

## Ściąga na pytania (każda osoba powinna to umieć)

- **Co to jest ziarnistość i jaka jest u nas?** Co oznacza jeden wiersz faktów. U nas jedna pozycja zamówienia.
- **Dlaczego nie sumujemy `TotalDue`?** To kwota całego zamówienia, więc na poziomie pozycji zsumowałaby się wielokrotnie (Lista II, zad. 3).
- **Klucz zastępczy vs biznesowy?** `product_key` nadaliśmy sami. `product_id` pochodzi z SQL Server i zostaje jako zwykły atrybut.
- **Po co `salesperson_key = 0`?** Żeby zamówienia online nie miały `NULL` w kluczu obcym.
- **Czym różni się `PRIMARY KEY`/`ORDER BY` w ClickHouse od SQL Server?** W ClickHouse to porządek sortowania i indeks rzadki, który **nie wymusza unikalności**.
- **Jak sprawdzacie relacje bez kluczy obcych?** Zapytaniem `LEFT ANTI JOIN`, oczekiwany wynik to 0.
- **Gwiazda czy płatek i dlaczego?** Gwiazda: mniej JOIN-ów, lepsza dla BI, redundancja tania dzięki `LowCardinality`.
- **Miary addytywne vs nieaddytywne?** `line_total` i `order_qty` można sumować. `unit_price` i `unit_price_discount` (ułamek) nie.
- **Ile kosztowałoby to po trialu?** Plan Basic: ok. 40 USD miesięcznie przy 8 h dziennie w dni robocze, ok. 160 USD przy pracy całą dobę.
- **Czym jest `MergeTree`?** Silnik, który zapisuje dane w porcjach i scala je w tle.

---

## Źródła (do slajdu końcowego)

- Cennik ClickHouse Cloud: https://clickhouse.com/pricing
- Rozliczenia i trial: https://clickhouse.com/docs/cloud/manage/billing/overview
- Konektor Power BI (Microsoft Learn): https://learn.microsoft.com/en-us/power-query/connectors/clickhouse
- Funkcje okna w ClickHouse: https://clickhouse.com/docs/sql-reference/window-functions
- Kimball – techniki modelowania wymiarowego: https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling/
