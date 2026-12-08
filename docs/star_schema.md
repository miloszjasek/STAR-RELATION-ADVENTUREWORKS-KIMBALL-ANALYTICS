# Laboratorium 6 – Projekt modelu wielowymiarowego (ClickHouse)

Powiązane dokumenty: [Lista.pdf](Lista.pdf) | [Checklista.md](Checklista.md) | [wyniki.txt](wyniki.txt)  
Źródło danych: **AdventureWorks2014** (SQL Server, model OLTP — zwalidowany na kontenerze `mssql`)  
Docelowy system: **ClickHouse** (model OLAP)

---

## 1. Założenia modelu (4 kroki wg Kimballa)

1. **Proces biznesowy**: Sprzedaż (zamówienia sprzedażowe na bazie `Sales.SalesOrderHeader` oraz `Sales.SalesOrderDetail`).
2. **Ziarnistość tabeli faktów**: **1 wiersz = 1 pozycja zamówienia** (odpowiada pojedynczemu wierszowi w `Sales.SalesOrderDetail` identyfikowanemu przez `SalesOrderDetailID`, wzbogaconemu o kontekst z nagłówka `Sales.SalesOrderHeader`).
3. **Wymiary (5 tabel)**:
   - `Calendar` – kiedy (wymagany wymiar daty; nazwa `Calendar` zamiast `Date`, aby uniknąć kolizji ze słowem kluczowym typu `Date` w SQL/ClickHouse),
   - `Product` – co (zdenormalizowany produkt + podkategoria + kategoria + nazwa modelu),
   - `Customer` – kto kupił (klient indywidualny lub sklep),
   - `Territory` – gdzie (terytorium, kraj, grupa regionów),
   - `Salesperson` – kto sprzedał (przedstawiciel handlowy; z rekordem technicznym `0` dla zamówień online bez przypisanego sprzedawcy).
4. **Fakty (miary)**: `order_qty` (liczba sztuk), `unit_price` (cena jednostkowa), `unit_price_discount` (rabat jednostkowy), `line_total` (wartość pozycji).

### Dlaczego faktem jest pozycja zamówienia, a nie całe zamówienie?
- **Relacja 1:N między zamówieniem a produktami**: Jedno zamówienie zawiera wiele produktów. Gdyby ziarnistością było całe zamówienie (`Sales.SalesOrderHeader`), nie dałoby się przypisać `product_key` do faktu — niemożliwe byłyby analizy sprzedaży wg kategorii produktów, ranking produktów (`OVER`) oraz normalizacja produktu w płatku śniegu.
- **Zasada atomowej ziarnistości**: Z pozycji zamówienia zawsze można zagregować dane w górę do poziomu zamówienia (`COUNT(DISTINCT sales_order_id)` dla liczby zamówień, `SUM(line_total)` z `GROUP BY sales_order_id` dla wartości pozycji w zamówieniu). W drugą stronę zejść się nie da.
- **Dlaczego nie osobna tabela `Order` i czym są wymiary zdegenerowane**: Kontekst z `SalesOrderHeader` jest rozbijany na właściwe wymiary gwiazdy (`OrderDate` → `Calendar`, `CustomerID` → `Customer`, `TerritoryID` → `Territory`, `SalesPersonID` → `Salesperson`). Pozostałe atrybuty samego zamówienia (`sales_order_id`, `sales_order_detail_id`, `online_order_flag`) trafiają bezpośrednio do `Sales` jako tzw. **wymiary zdegenerowane** (*degenerate dimensions*).
- **Uwaga dot. `TotalDue`**: Kolumny `TotalDue` z `Sales.SalesOrderHeader` (wartość całego zamówienia wraz z podatkiem i transportem: `123 216 786.1159`) nie sumujemy w `Sales` na ziarnistości pozycji, żeby uniknąć wielokrotnego zliczania przy zamówieniach wielopozycyjnych. Główną miarą przychodu jest `line_total` (`109 846 381.399888` dla `121 317` pozycji).
- **Obsługa `SalesPersonID IS NULL`**: Walidacja potwierdziła podział 1:1 — wszystkie `27 659` zamówień online (`OnlineOrderFlag = 1`) mają `SalesPersonID IS NULL`, a wszystkie `3 806` zamówień offline (`OnlineOrderFlag = 0`) mają przypisanego handlowca. W `Salesperson` dodajemy techniczny wiersz `salesperson_key = 0` (`'No salesperson (Online)'`), co eliminuje `NULL`-e na kluczu obcym w tabeli faktów.

---

## 2. Diagram ER – Schemat gwiazdy

```mermaid
erDiagram
    Sales {
        UInt32 date_key
        UInt32 product_key
        UInt32 customer_key
        UInt32 territory_key
        UInt32 salesperson_key
        Int32 sales_order_id
        Int32 sales_order_detail_id
        UInt8 online_order_flag
        Int32 order_qty
        Decimal18_4 unit_price
        Decimal18_4 unit_price_discount
        Decimal18_6 line_total
    }

    Calendar {
        UInt32 date_key PK
        Date full_date
        UInt16 year
        UInt8 quarter
        UInt8 month
        String month_name
        String year_month
        UInt8 day_of_month
        UInt8 day_of_week
        String day_name
        UInt8 is_weekend
    }

    Product {
        UInt32 product_key PK
        Int32 product_id
        String product_name
        String product_number
        String color
        String product_line
        String class
        Decimal18_4 standard_cost
        Decimal18_4 list_price
        String price_category
        String model_name
        String subcategory_name
        String category_name
    }

    Customer {
        UInt32 customer_key PK
        Int32 customer_id
        String customer_type
        String customer_name
        String first_name
        String last_name
        String store_name
    }

    Territory {
        UInt32 territory_key PK
        Int32 territory_id
        String territory_name
        String country_region_code
        String territory_group
    }

    Salesperson {
        UInt32 salesperson_key PK
        Int32 salesperson_id
        String full_name
        String first_name
        String last_name
        String assigned_territory
        Decimal18_4 sales_quota
        Decimal18_4 bonus
        Decimal10_4 commission_pct
    }

    Calendar ||--o{ Sales : "date_key"
    Product ||--o{ Sales : "product_key"
    Customer ||--o{ Sales : "customer_key"
    Territory ||--o{ Sales : "territory_key"
    Salesperson ||--o{ Sales : "salesperson_key"
```

---

## 3. Struktura tabel (schemat gwiazdy) i mapowanie na AdventureWorks2014

> **Uwaga dot. ClickHouse**: ClickHouse nie wymusza ograniczeń `FOREIGN KEY`, a w silniku `MergeTree` klucz z `ORDER BY` / `PRIMARY KEY` służy jako rzadki indeks (*sparse index*) i określa fizyczne sortowanie na dysku (nie wymusza unikalności). Relacje między `Sales` a wymiarami mają charakter logiczny i będą weryfikowane zapytaniami kontrolnymi w Zadaniu 3.

### `Sales` (Tabela faktów)
Silnik: `MergeTree() ORDER BY (date_key, territory_key, product_key, sales_order_id, sales_order_detail_id)`

| Kolumna | Typ w ClickHouse | Rola | Źródło w AdventureWorks2014 |
|---|---|---|---|
| `date_key` | `UInt32` | Klucz obcy (logiczny) → `Calendar` | `Sales.SalesOrderHeader.OrderDate` (`YYYYMMDD`) |
| `product_key` | `UInt32` | Klucz obcy (logiczny) → `Product` | Mapowanie po `SalesOrderDetail.ProductID` |
| `customer_key` | `UInt32` | Klucz obcy (logiczny) → `Customer` | Mapowanie po `SalesOrderHeader.CustomerID` |
| `territory_key` | `UInt32` | Klucz obcy (logiczny) → `Territory` | Mapowanie po `SalesOrderHeader.TerritoryID` |
| `salesperson_key` | `UInt32` | Klucz obcy (logiczny) → `Salesperson` (`0` gdy `NULL`) | Mapowanie po `SalesOrderHeader.SalesPersonID` |
| `sales_order_id` | `Int32` | Wymiar zdegenerowany (do `COUNT(DISTINCT)`) | `Sales.SalesOrderDetail.SalesOrderID` |
| `sales_order_detail_id` | `Int32` | Wymiar zdegenerowany (unikalny ID linii) | `Sales.SalesOrderDetail.SalesOrderDetailID` |
| `online_order_flag` | `UInt8` | Wymiar zdegenerowany (`1` online / `0` offline) | `Sales.SalesOrderHeader.OnlineOrderFlag` |
| `order_qty` | `Int32` | Miara (liczba sprzedanych sztuk) | `Sales.SalesOrderDetail.OrderQty` |
| `unit_price` | `Decimal(18, 4)` | Miara (cena jednostkowa) | `Sales.SalesOrderDetail.UnitPrice` |
| `unit_price_discount` | `Decimal(18, 4)` | Miara (rabat jednostkowy) | `Sales.SalesOrderDetail.UnitPriceDiscount` |
| `line_total` | `Decimal(18, 6)` | Miara główna (wartość sprzedaży pozycji; 6 miejsc zachowuje pełną precyzję `numeric`) | `Sales.SalesOrderDetail.LineTotal` |

### `Calendar` (Wymiar daty)
Silnik: `MergeTree() ORDER BY date_key` (zakres zamówień w bazie: `2011-05-31` – `2014-06-30`; generujemy pełne lata `2011-01-01` – `2014-12-31`)

| Kolumna | Typ w ClickHouse | Rola / opis |
|---|---|---|
| `date_key` | `UInt32` | Klucz zastępczy w formacie `YYYYMMDD` (np. `20130415`) |
| `full_date` | `Date` | Pełna data |
| `year` | `UInt16` | Rok (`2011..2014`) |
| `quarter` | `UInt8` | Kwartał (`1..4`) |
| `month` | `UInt8` | Numer miesiąca (`1..12`) |
| `month_name` | `LowCardinality(String)` | Nazwa miesiąca |
| `year_month` | `String` | Format `YYYY-MM` |
| `day_of_month` | `UInt8` | Dzień miesiąca (`1..31`) |
| `day_of_week` | `UInt8` | Dzień tygodnia (`1..7`) |
| `day_name` | `LowCardinality(String)` | Nazwa dnia tygodnia |
| `is_weekend` | `UInt8` | Flaga weekendu (`0`/`1`) |

### `Product` (Wymiar produktu – zdenormalizowany)
Silnik: `MergeTree() ORDER BY product_key`  
Źródło: `Production.Product` + `LEFT JOIN Production.ProductSubcategory` + `LEFT JOIN Production.ProductCategory` + `LEFT JOIN Production.ProductModel`  
*(Spośród 504 produktów aż 209 nie ma podkategorii i modelu, choć wśród sprzedanych 121 317 pozycji wszystkie mają podkategorię i model — `LEFT JOIN` zachowuje spójność dla całego katalogu; na `ProductLine` i `Class` stosujemy `TRIM()`, bo w SQL Server są typu `nchar`.)*

| Kolumna | Typ w ClickHouse | Rola | Źródło w AdventureWorks2014 |
|---|---|---|---|
| `product_key` | `UInt32` | Klucz zastępczy (`1..N`) | Wygenerowany w ETL |
| `product_id` | `Int32` | Klucz biznesowy | `Production.Product.ProductID` |
| `product_name` | `String` | Nazwa produktu | `Production.Product.Name` |
| `product_number` | `String` | Kod produktu | `Production.Product.ProductNumber` |
| `color` | `LowCardinality(String)` | Kolor (`'NoColor'` dla `NULL`) | `Production.Product.Color` |
| `product_line` | `LowCardinality(String)` | Linia (`Road`/`Mountain`/`Touring`/`Standard`/`Other`) | `TRIM(Production.Product.ProductLine)` |
| `class` | `LowCardinality(String)` | Klasa (`High`/`Medium`/`Low`/`Other`) | `TRIM(Production.Product.Class)` |
| `standard_cost` | `Decimal(18, 4)` | Koszt standardowy | `Production.Product.StandardCost` |
| `list_price` | `Decimal(18, 4)` | Cena katalogowa | `Production.Product.ListPrice` |
| `price_category` | `LowCardinality(String)` | Przedział cenowy (`Inexpensive`/`Regular`/`High`/`Expensive`) | Wyliczone z `ListPrice` |
| `model_name` | `LowCardinality(String)` | Nazwa modelu (`'NoModel'` dla `NULL`) | `Production.ProductModel.Name` |
| `subcategory_name` | `LowCardinality(String)` | Nazwa podkategorii (`'NoSubcategory'` dla `NULL`) | `Production.ProductSubcategory.Name` |
| `category_name` | `LowCardinality(String)` | Nazwa kategorii (`'NoCategory'` dla `NULL`) | `Production.ProductCategory.Name` |

### `Customer` (Wymiar klienta – zdenormalizowany)
Silnik: `MergeTree() ORDER BY customer_key`  
Źródło: `Sales.Customer` + `LEFT JOIN Person.Person` (po `PersonID = BusinessEntityID`) + `LEFT JOIN Sales.Store` (po `StoreID = BusinessEntityID`).  
*(Zwalidowano: 18 484 klientów indywidualnych, 701 sklepów bez kontaktu i 635 sklepów z osobą kontaktową; 0 rekordów bez obu identyfikatorów.)*

| Kolumna | Typ w ClickHouse | Rola | Źródło w AdventureWorks2014 |
|---|---|---|---|
| `customer_key` | `UInt32` | Klucz zastępczy (`1..N`) | Wygenerowany w ETL |
| `customer_id` | `Int32` | Klucz biznesowy | `Sales.Customer.CustomerID` |
| `customer_type` | `LowCardinality(String)` | `'Store'` (`StoreID IS NOT NULL`) lub `'Individual'` | Z `StoreID` / `PersonID` |
| `customer_name` | `String` | Nazwa sklepu lub `LastName, FirstName` | `Sales.Store.Name` / `Person.Person` |
| `first_name` | `String` | Imię (lub `'NoContact'` dla sklepów bez osoby kontaktowej) | `Person.Person.FirstName` |
| `last_name` | `String` | Nazwisko (lub `'NoContact'` dla sklepów bez osoby kontaktowej) | `Person.Person.LastName` |
| `store_name` | `String` | Nazwa sklepu (lub `'NoStore'` dla klientów indywidualnych) | `Sales.Store.Name` |

### `Territory` (Wymiar terytorium)
Silnik: `MergeTree() ORDER BY territory_key`  
Źródło: `Sales.SalesTerritory` (10 terytoriów, `TerritoryID` 1..10, 0 wartości `NULL` w zamówieniach)

| Kolumna | Typ w ClickHouse | Rola | Źródło w AdventureWorks2014 |
|---|---|---|---|
| `territory_key` | `UInt32` | Klucz zastępczy (`1..N`) | Wygenerowany w ETL |
| `territory_id` | `Int32` | Klucz biznesowy | `Sales.SalesTerritory.TerritoryID` |
| `territory_name` | `LowCardinality(String)` | Nazwa terytorium | `Sales.SalesTerritory.Name` |
| `country_region_code` | `LowCardinality(String)` | Kod kraju (`US`, `CA`, `GB`, `DE`, `FR`, `AU`) | `Sales.SalesTerritory.CountryRegionCode` |
| `territory_group` | `LowCardinality(String)` | Grupa regionów (`North America`, `Europe`, `Pacific`) | `Sales.SalesTerritory.[Group]` |

### `Salesperson` (Wymiar sprzedawcy)
Silnik: `MergeTree() ORDER BY salesperson_key`  
Źródło: `Sales.SalesPerson` (17 handlowców, z czego 3 bez przypisanego terytorium) + `INNER JOIN Person.Person` (po `BusinessEntityID`) + `LEFT JOIN Sales.SalesTerritory` (po `TerritoryID`), plus techniczny wiersz `salesperson_key = 0` dla zamówień online (`SalesOrderHeader.SalesPersonID IS NULL`).

| Kolumna | Typ w ClickHouse | Rola | Źródło w AdventureWorks2014 |
|---|---|---|---|
| `salesperson_key` | `UInt32` | Klucz zastępczy (`0` = online/brak, `1..N` = sprzedawcy) | Wygenerowany w ETL |
| `salesperson_id` | `Nullable(Int32)` | Klucz biznesowy (`NULL` dla klucza `0`) | `Sales.SalesPerson.BusinessEntityID` |
| `full_name` | `String` | `LastName, FirstName` lub `'Online (No Salesperson)'` | `Person.Person` |
| `first_name` | `String` | Imię sprzedawcy (lub `'Online'` dla klucza `0`) | `Person.Person.FirstName` |
| `last_name` | `String` | Nazwisko sprzedawcy (lub `'NoSalesperson'` dla klucza `0`) | `Person.Person.LastName` |
| `assigned_territory` | `LowCardinality(String)` | Przypisane terytorium handlowca (`'Unassigned'` / `'Online'`) | `Sales.SalesTerritory.Name` (po `SalesPerson.TerritoryID`) |
| `sales_quota` | `Nullable(Decimal(18, 4))` | Plan sprzedażowy (`NULL` gdy brak planu — nie zastępujemy `0`, by nie zaniżać `AVG`) | `Sales.SalesPerson.SalesQuota` |
| `bonus` | `Decimal(18, 4)` | Premia (`0` dla klucza `0`) | `Sales.SalesPerson.Bonus` |
| `commission_pct` | `Decimal(10, 4)` | Procent prowizji (`0` dla klucza `0`) | `Sales.SalesPerson.CommissionPct` |

---

## 4. Wariant płatka śniegu (Snowflake: `Product → ProductModel`) i uzasadnienie wyboru

W wariancie płatka śniegu wyjmujemy z tabeli `Product` wspólne atrybuty klasyfikacyjne serii/modelu produktu (które w naszych danych z `Product.csv` są w 100% determinowane przez model — zero wyjątków na wszystkich 504 produktach) i przenosimy je do podtabeli **`ProductModel`**:

- **`Product`** *(konkretny wariant / SKU)*: zostają `product_key`, `product_id`, `product_model_key` (FK → `ProductModel`), `product_name`, `product_number`, `color`, `class`, `standard_cost`, `list_price`, `price_category`.
- **`ProductModel`** *(120 wierszy: 119 używanych modeli + techniczny rekord `0` = `'NoModel'` dla 209 komponentów bez modelu)*:
  - `product_model_key` (`UInt32` PK),
  - `product_model_id` (`Nullable(Int32)` — `Production.ProductModel.ProductModelID`, `NULL` dla `'NoModel'`),
  - `model_name` (`String`),
  - `product_line` (`LowCardinality(String)`),
  - `subcategory_name` (`LowCardinality(String)`),
  - `category_name` (`LowCardinality(String)`).

### Diagram ER – Wariant płatka śniegu

```mermaid
erDiagram
    Sales {
        UInt32 date_key
        UInt32 product_key
        UInt32 customer_key
        UInt32 territory_key
        UInt32 salesperson_key
        Int32 sales_order_id
        Int32 sales_order_detail_id
        UInt8 online_order_flag
        Int32 order_qty
        Decimal18_4 unit_price
        Decimal18_4 unit_price_discount
        Decimal18_6 line_total
    }

    Calendar {
        UInt32 date_key PK
        Date full_date
        UInt16 year
        UInt8 quarter
        UInt8 month
        String month_name
        String year_month
    }

    Product {
        UInt32 product_key PK
        Int32 product_id
        UInt32 product_model_key
        String product_name
        String product_number
        String color
        String class
        Decimal18_4 standard_cost
        Decimal18_4 list_price
        String price_category
    }

    ProductModel {
        UInt32 product_model_key PK
        Int32 product_model_id
        String model_name
        String product_line
        String subcategory_name
        String category_name
    }

    Customer {
        UInt32 customer_key PK
        Int32 customer_id
        String customer_type
        String customer_name
    }

    Territory {
        UInt32 territory_key PK
        Int32 territory_id
        String territory_name
        String country_region_code
        String territory_group
    }

    Salesperson {
        UInt32 salesperson_key PK
        Int32 salesperson_id
        String full_name
        String assigned_territory
        Decimal18_4 sales_quota
        Decimal18_4 bonus
        Decimal10_4 commission_pct
    }

    Calendar ||--o{ Sales : "date_key"
    Product ||--o{ Sales : "product_key"
    ProductModel ||--o{ Product : "product_model_key"
    Customer ||--o{ Sales : "customer_key"
    Territory ||--o{ Sales : "territory_key"
    Salesperson ||--o{ Sales : "salesperson_key"
```

### Uzasadnienie: dlaczego schemat gwiazdy jest lepszy dla ClickHouse?
1. **Mniej złączeń i szybsze zapytania**: W schemacie gwiazdy analiza sprzedaży wg kategorii, podkategorii, linii czy modelu wymaga tylko 1 złączenia (`Sales → Product`), a w płatku śniegu wymusza już 2 złączenia (`Sales → Product → ProductModel`). ClickHouse jest zoptymalizowany pod szybkie skany kolumnowe z minimalną liczbą `JOIN`-ów.
2. **Brak cykli i prostota dla BI**: Wszystkie 5 wymiarów łączy się bezpośrednio z `Sales` w układzie czystej gwiazdy, bez rozgałęzień w głąb, co upraszcza zarówno SQL, jak i konfigurację w narzędziach BI (np. Power BI).
3. **Minimalny koszt redundancji**: Przy zaledwie 504 wierszach w `Product` i obsłudze `LowCardinality(String)` (kodowanie słownikowe w ClickHouse) trzymanie `model_name`, `product_line`, `subcategory_name` i `category_name` bezpośrednio w `Product` nie powoduje istotnego narzutu pamięci, a oszczędza zbędne złączenie.

---

## 5. Kod DBML dla `dbdiagram.io`

### Schemat gwiazdy (DBML)

```dbml
Table Sales [headercolor: #c0392b] {
  date_key UInt32 [not null, ref: > Calendar.date_key]
  product_key UInt32 [not null, ref: > Product.product_key]
  customer_key UInt32 [not null, ref: > Customer.customer_key]
  territory_key UInt32 [not null, ref: > Territory.territory_key]
  salesperson_key UInt32 [not null, ref: > Salesperson.salesperson_key]
  sales_order_id Int32 [not null]
  sales_order_detail_id Int32 [not null]
  online_order_flag UInt8 [not null]
  order_qty Int32 [not null]
  unit_price decimal(18,4) [not null]
  unit_price_discount decimal(18,4) [not null]
  line_total decimal(18,6) [not null]
}

Table Calendar [headercolor: #2980b9] {
  date_key UInt32 [pk]
  full_date Date [not null]
  year UInt16 [not null]
  quarter UInt8 [not null]
  month UInt8 [not null]
  month_name String [not null]
  year_month String [not null]
  day_of_month UInt8 [not null]
  day_of_week UInt8 [not null]
  day_name String [not null]
  is_weekend UInt8 [not null]
}

Table Product [headercolor: #2980b9] {
  product_key UInt32 [pk]
  product_id Int32 [not null]
  product_name String [not null]
  product_number String [not null]
  color String [not null]
  product_line String [not null]
  "class" String [not null]
  standard_cost decimal(18,4) [not null]
  list_price decimal(18,4) [not null]
  price_category String [not null]
  model_name String [not null]
  subcategory_name String [not null]
  category_name String [not null]
}

Table Customer [headercolor: #2980b9] {
  customer_key UInt32 [pk]
  customer_id Int32 [not null]
  customer_type String [not null]
  customer_name String [not null]
  first_name String [not null]
  last_name String [not null]
  store_name String [not null]
}

Table Territory [headercolor: #2980b9] {
  territory_key UInt32 [pk]
  territory_id Int32 [not null]
  territory_name String [not null]
  country_region_code String [not null]
  territory_group String [not null]
}

Table Salesperson [headercolor: #2980b9] {
  salesperson_key UInt32 [pk]
  salesperson_id Int32
  full_name String [not null]
  first_name String [not null]
  last_name String [not null]
  assigned_territory String [not null]
  sales_quota decimal(18,4)
  bonus decimal(18,4) [not null]
  commission_pct decimal(10,4) [not null]
}
```

### Wariant płatka śniegu (DBML)

```dbml
Table Sales [headercolor: #c0392b] {
  date_key UInt32 [not null, ref: > Calendar.date_key]
  product_key UInt32 [not null, ref: > Product.product_key]
  customer_key UInt32 [not null, ref: > Customer.customer_key]
  territory_key UInt32 [not null, ref: > Territory.territory_key]
  salesperson_key UInt32 [not null, ref: > Salesperson.salesperson_key]
  sales_order_id Int32 [not null]
  sales_order_detail_id Int32 [not null]
  online_order_flag UInt8 [not null]
  order_qty Int32 [not null]
  unit_price decimal(18,4) [not null]
  unit_price_discount decimal(18,4) [not null]
  line_total decimal(18,6) [not null]
}

Table Calendar [headercolor: #2980b9] {
  date_key UInt32 [pk]
  full_date Date [not null]
  year UInt16 [not null]
  quarter UInt8 [not null]
  month UInt8 [not null]
  month_name String [not null]
  year_month String [not null]
  day_of_month UInt8 [not null]
  day_of_week UInt8 [not null]
  day_name String [not null]
  is_weekend UInt8 [not null]
}

Table Product [headercolor: #2980b9] {
  product_key UInt32 [pk]
  product_id Int32 [not null]
  product_model_key UInt32 [not null, ref: > ProductModel.product_model_key]
  product_name String [not null]
  product_number String [not null]
  color String [not null]
  "class" String [not null]
  standard_cost decimal(18,4) [not null]
  list_price decimal(18,4) [not null]
  price_category String [not null]
}

Table ProductModel [headercolor: #16a085] {
  product_model_key UInt32 [pk]
  product_model_id Int32
  model_name String [not null]
  product_line String [not null]
  subcategory_name String [not null]
  category_name String [not null]
}

Table Customer [headercolor: #2980b9] {
  customer_key UInt32 [pk]
  customer_id Int32 [not null]
  customer_type String [not null]
  customer_name String [not null]
  first_name String [not null]
  last_name String [not null]
  store_name String [not null]
}

Table Territory [headercolor: #2980b9] {
  territory_key UInt32 [pk]
  territory_id Int32 [not null]
  territory_name String [not null]
  country_region_code String [not null]
  territory_group String [not null]
}

Table Salesperson [headercolor: #2980b9] {
  salesperson_key UInt32 [pk]
  salesperson_id Int32
  full_name String [not null]
  first_name String [not null]
  last_name String [not null]
  assigned_territory String [not null]
  sales_quota decimal(18,4)
  bonus decimal(18,4) [not null]
  commission_pct decimal(10,4) [not null]
}
```

---

## 6. Sumy kontrolne z walidacji `AdventureWorks2014` (do weryfikacji po imporcie do ClickHouse)

Zapisane z [wyniki.txt](wyniki.txt):
- **Liczba wierszy w `Sales` (`SalesOrderDetail`)**: `121 317`
- **Liczba unikalnych zamówień (`SalesOrderID`)**: `31 465` (`3 806` z handlowcem / `OnlineOrderFlag = 0`, `27 659` online / `OnlineOrderFlag = 1`)
- **Suma sztuk (`SUM(order_qty)`)**: `274 914`
- **Suma sprzedaży (`SUM(line_total)`)**: `109 846 381.399888`
- **Zakres dat zamówień (`OrderDate`)**: `2011-05-31` – `2014-06-30`
- **Liczność wymiarów**: `Product` = `504` (`ProductModel` = `128`, 119 użytych w produktach), `Customer` = `19 820` (`18 484` indywidualnych + `701` samych sklepów + `635` sklepów z kontaktem), `Territory` = `10`, `Salesperson` = `17` + 1 wiersz techniczny `0` = `18`.
