# Laboratorium 6 – Zapytania analityczne (ClickHouse)

Powiązane dokumenty: [star_schema.md](star_schema.md) | [analytical_queries.sql](../analytical_queries.sql)  
Baza danych: `adventureworks_olap` (ClickHouse – model gwiazdy)

---

## 1. Analiza sprzedaży w czasie i według kanału sprzedaży

**Pytanie biznesowe:** Jak kształtowała się sprzedaż w ujęciu rocznym i kwartalnym oraz jaki udział w przychodach i liczbie zamówień ma kanał internetowy (`Online`) względem sprzedaży stacjonarnej / B2B (`Offline`)?

```sql
SELECT
    c.year AS rok,
    c.quarter AS kwartal,
    if(s.online_order_flag = 1, 'Online', 'Offline / B2B') AS kanal_sprzedazy,
    uniqExact(s.sales_order_id) AS liczba_zamowien,
    sum(s.order_qty) AS sprzedane_sztuki,
    round(sum(s.line_total), 2) AS przychod_calkowity,
    round(sum(s.line_total) / uniqExact(s.sales_order_id), 2) AS srednia_wartosc_zamowienia
FROM adventureworks_olap.Sales AS s
INNER JOIN adventureworks_olap.Calendar AS c ON s.date_key = c.date_key
GROUP BY c.year, c.quarter, kanal_sprzedazy
ORDER BY c.year ASC, c.quarter ASC, przychod_calkowity DESC;
```

**Znaczenie w modelu:** Wykorzystuje wymiar czasu `Calendar` oraz wymiar zdegenerowany `online_order_flag` z tabeli faktów `Sales`, eliminując konieczność łączenia osobnej tabeli nagłówków zamówień.

---

## 2. Analiza sprzedaży i marży według kategorii oraz półki cenowej

**Pytanie biznesowe:** Które kategorie produktów oraz przedziały cenowe generują największy przychód i najwyższy zysk brutto firmy?

```sql
SELECT
    p.category_name AS kategoria,
    p.price_category AS polka_cenowa,
    sum(s.order_qty) AS sprzedane_sztuki,
    round(sum(s.line_total), 2) AS przychod,
    round(sum(s.line_total - (p.standard_cost * s.order_qty)), 2) AS szacowany_zysk_brutto,
    round(sum(s.line_total) * 100.0 / sum(sum(s.line_total)) OVER (), 2) AS udzial_procentowy
FROM adventureworks_olap.Sales AS s
INNER JOIN adventureworks_olap.Product AS p ON s.product_key = p.product_key
GROUP BY p.category_name, p.price_category
ORDER BY kategoria ASC, przychod DESC;
```

**Porównanie OLTP vs OLAP (Zadanie 5):**
- W oryginalnej bazie **AdventureWorks2014 (OLTP)** uzyskanie sprzedaży po kategoriach wymagało **3 operacji `JOIN`** (`SalesOrderDetail` → `Product` → `ProductSubcategory` → `ProductCategory`).
- W naszym modelu **OLAP (schemat gwiazdy)** wystarczy **1 operacja `JOIN`** (`Sales` → `Product`), ponieważ hierarchia produktu została zdenormalizowana w procesie ETL (`parse_data.py`).

---

## 3. Identyfikacja Top 10 klientów generujących największą sprzedaż

**Pytanie biznesowe:** Kim są najwięksi odbiorcy firmy pod względem łącznego przychodu i jak kształtuje się ich średnia wartość zamówienia?

```sql
SELECT
    cu.customer_id,
    cu.customer_name AS klient,
    cu.customer_type AS typ_klienta,
    uniqExact(s.sales_order_id) AS liczba_zamowien,
    sum(s.order_qty) AS kupione_sztuki,
    round(sum(s.line_total), 2) AS laczny_przychod,
    round(sum(s.line_total) / uniqExact(s.sales_order_id), 2) AS srednia_wartosc_zamowienia
FROM adventureworks_olap.Sales AS s
INNER JOIN adventureworks_olap.Customer AS cu ON s.customer_key = cu.customer_key
GROUP BY cu.customer_id, cu.customer_name, cu.customer_type
ORDER BY laczny_przychod DESC
LIMIT 10;
```

**Znaczenie w modelu:** Dzięki denormalizacji wymiaru `Customer` (połączenie `Sales.Customer`, `Person.Person` i `Sales.Store`) zapytanie jednym złączeniem obsługuje zarówno sklepy B2B (`Store`), jak i klientów indywidualnych (`Individual`).

---

## 4. Porównanie wyników sprzedaży według regionów i grup terytorialnych

**Pytanie biznesowe:** Jak rozkłada się sprzedaż pomiędzy poszczególnymi regionami i jaki jest udział każdego terytorium wewnątrz jego grupy kontynentalnej (`territory_group`)?

```sql
SELECT
    t.territory_group AS grupa_terytorialna,
    t.territory_name AS region,
    t.country_region_code AS kod_kraju,
    uniqExact(s.sales_order_id) AS liczba_zamowien,
    sum(s.order_qty) AS sprzedane_sztuki,
    round(sum(s.line_total), 2) AS przychod,
    round(
        sum(s.line_total) * 100.0 / sum(sum(s.line_total)) OVER (PARTITION BY t.territory_group),
        2
    ) AS udzial_w_grupie_proc
FROM adventureworks_olap.Sales AS s
INNER JOIN adventureworks_olap.Territory AS t ON s.territory_key = t.territory_key
GROUP BY t.territory_group, t.territory_name, t.country_region_code
ORDER BY grupa_terytorialna ASC, przychod DESC;
```

---

## 5. Ranking Top 3 produktów w każdej kategorii (funkcja okna `OVER`)

**Pytanie biznesowe:** Które 3 konkretne produkty generują najwyższy przychód wewnątrz każdej kategorii produktowej?

```sql
SELECT
    kategoria,
    podkategoria,
    model,
    produkt,
    sprzedane_sztuki,
    przychod,
    pozycja_w_rankingu
FROM (
    SELECT
        p.category_name AS kategoria,
        p.subcategory_name AS podkategoria,
        p.model_name AS model,
        p.product_name AS produkt,
        sum(s.order_qty) AS sprzedane_sztuki,
        round(sum(s.line_total), 2) AS przychod,
        dense_rank() OVER (
            PARTITION BY p.category_name
            ORDER BY sum(s.line_total) DESC
        ) AS pozycja_w_rankingu
    FROM adventureworks_olap.Sales AS s
    INNER JOIN adventureworks_olap.Product AS p ON s.product_key = p.product_key
    GROUP BY p.category_name, p.subcategory_name, p.model_name, p.product_name
)
WHERE pozycja_w_rankingu <= 3
ORDER BY kategoria ASC, pozycja_w_rankingu ASC;
```

---

## 6. Wyniki przedstawicieli handlowych (`Salesperson`)

**Pytanie biznesowe:** Jakie przychody generują poszczególni przedstawiciele handlowi w kanale B2B/offline i jak wygląda ich ranking?

```sql
SELECT
    sp.full_name AS handlowiec,
    sp.assigned_territory AS przypisany_region,
    sp.sales_quota AS biezacy_plan_kwartalny,
    uniqExact(s.sales_order_id) AS obsluzone_zamowienia,
    sum(s.order_qty) AS sprzedane_sztuki,
    round(sum(s.line_total), 2) AS wygenerowany_przychod,
    rank() OVER (ORDER BY sum(s.line_total) DESC) AS pozycja_handlowca
FROM adventureworks_olap.Sales AS s
INNER JOIN adventureworks_olap.Salesperson AS sp ON s.salesperson_key = sp.salesperson_key
WHERE sp.salesperson_key > 0
GROUP BY sp.full_name, sp.assigned_territory, sp.sales_quota
ORDER BY wygenerowany_przychod DESC;
```

**Znaczenie w modelu:** Zastosowanie technicznego klucza `salesperson_key = 0` dla zamówień internetowych pozwala czysto odfiltrować zamówienia bez przypisanego sprzedawcy (`WHERE sp.salesperson_key > 0`) bez operowania na wartościach `NULL` w tabeli faktów.

**Uwaga:** `sales_quota` to bieżący plan **kwartalny** handlowca, a przychód obejmuje cały okres 2011–2014. Kolumna ma charakter informacyjny i nie służy do liczenia realizacji planu.
