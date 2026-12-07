# ClickHouse – analityczna baza danych na przykładzie AdventureWorks

**Scenariusz prezentacji – wersja do druku** · Systemy Business Intelligence, Laboratorium 6

| Czas | Osoba | Część | Slajdy |
|---|---|---|---|
| 0:00 – 3:20 | **Seweryn** | Otwarcie i charakterystyka ClickHouse | 1–5 |
| 3:20 – 6:30 | **Piotr** | Model wielowymiarowy i przygotowanie danych | 6–9 |
| 6:30 – 9:30 | **Miłosz** | Zapytania analityczne (Q2 na żywo) | 10–15 |
| 9:30 – 12:30 | **Michał** | Porównanie z SQL Server, ocena i wnioski | 16–18 |

> Pola `____` uzupełnić przed drukiem liczbami z pomiarów (slajdy 15 i 16).

<div style="page-break-after: always;"></div>

## Seweryn (0:00 – 3:20)

### Slajd 1 – Tytuł · 0:00 · ~20 s

**Na slajdzie:** „ClickHouse – analityczna baza danych na przykładzie AdventureWorks”, skład grupy.

Dzień dobry. Nasza grupa zajmowała się ClickHouse'em. Powiemy, czym jest to narzędzie, pokażemy model gwiazdy zbudowany na AdventureWorks, uruchomimy na nim kilka zapytań i na koniec ocenimy, do czego się nadaje.

---

### Slajd 2 – Czym jest ClickHouse · ~30 s

**Na slajdzie:** logo, „kolumnowy system bazodanowy (DBMS) do OLAP, open source”, przykładowe zastosowania.

ClickHouse to kolumnowy system zarządzania bazą danych (DBMS) do analityki, czyli do szybkich zapytań agregujących na dużych zbiorach. Powstał w Yandexie do analityki ruchu na stronach i jest open source. Typowe zastosowania to dashboardy, analityka w czasie rzeczywistym, logi i dane z kliknięć, czyli sytuacje, w których mamy miliony lub miliardy wierszy i chcemy je szybko sumować i grupować.

---

### Slajd 3 – Architektura i rodzaj przetwarzania · ~70 s

**Na slajdzie:** rysunek „wierszowo vs kolumnowo”; punkty: kolumny, kompresja, MergeTree, indeks rzadki, OLAP.

Najważniejsze jest **składowanie kolumnowe**. Każda kolumna leży na dysku osobno. Jeśli zapytanie potrzebuje trzech kolumn z dwunastu, ClickHouse czyta tylko te trzy. Podobne wartości w kolumnie dobrze się kompresują.

Tabele działają na silniku **MergeTree**. Dane są dopisywane w porcjach, które ClickHouse w tle scala ze sobą. Przy tworzeniu tabeli podajemy `ORDER BY`. To fizyczny porządek danych i podstawa **indeksu rzadkiego**, który pozwala pomijać całe bloki danych. Ważne: **klucz główny nie wymusza unikalności**, a **kluczy obcych w ogóle nie ma**. Wrócimy do tego przy modelu.

To czyste **OLAP**: mało zapytań, ale każde czyta i agreguje dużo danych. Nie nadaje się do OLTP. `UPDATE` i `DELETE` to ciężkie operacje wykonywane w tle. Dlatego AdventureWorks w SQL Server zostaje bazą transakcyjną, a do ClickHouse ładujemy kopię danych przygotowaną pod analizę.

---

### Slajd 4 – Wersje i koszty · ~55 s

**Na slajdzie:** trzy punkty – open source lokalnie (0 zł) / nasz trial (300 USD na 30 dni) / przykład planu Basic (ok. 40 USD i ok. 160 USD miesięcznie).

Sam ClickHouse jest **darmowy i open source**. Jeśli postawimy go lokalnie, np. w Dockerze, **nie płacimy nic**, jedynie za własny sprzęt. My użyliśmy **ClickHouse Cloud na 30-dniowym trialu**. Dostaje się 300 dolarów kredytu, za które można postawić usługę, załadować dane i uruchamiać zapytania. Przy naszych 9 MB danych to aż nadto: według stawki planu Basic 300 dolarów to ok. **1 300 godzin pracy serwera**, a miesiąc ma ok. 730 godzin. Stałego darmowego planu w chmurze nie ma.

Gdybyśmy chcieli zostać po trialu, wystarczy najtańszy plan **Basic**: jeden serwer z 8 GB RAM, do 1 TB danych. Płaci się za godziny pracy (ok. **0,22 USD/h**) i za miejsce (ok. **25 USD za 1 TB miesięcznie**). Przykład: **dashboard sprzedaży używany w godzinach pracy**, 8 godzin dziennie przez 22 dni, to ok. 176 godzin, czyli **ok. 40 USD miesięcznie**. Gdy nikt nie pyta, usługa sama się usypia i nie płacimy. Gdyby działała całą dobę, wyszłoby ok. **160 USD miesięcznie**. Miejsce na nasze dane kosztuje praktycznie zero.

Koszt zależy więc głównie od tego, **jak długo usługa pracuje**, a nie od liczby zapytań. Częste zapytania nie dają jej się uśpić, więc pośrednio podnoszą rachunek. W planie Basic serwer ma stały rozmiar. W wyższym planie Scale przy dużym obciążeniu chmura sama dokłada mocy, więc wtedy intensywność zapytań wpływa na koszt bezpośrednio.

---

### Slajd 5 – Zalety i wady · ~20 s

**Na slajdzie:**

| Zalety | Wady |
|---|---|
| Bardzo szybkie agregacje na dużych danych | Brak wymuszania kluczy obcych i unikalności |
| Wysoka kompresja | Kosztowne `UPDATE`/`DELETE`, nie do OLTP |
| SQL z funkcjami okna + przydatne funkcje własne | Własny dialekt SQL do nauczenia |
| Open source, szybki start w chmurze | W chmurze brak stałego darmowego planu |

W skrócie: ClickHouse jest bardzo szybki przy czytaniu i agregowaniu, ale o spójność danych musimy zadbać sami.

<div style="page-break-after: always;"></div>

## Piotr (3:20 – 6:30)

### Slajd 6 – Proces i ziarnistość · ~45 s

**Na slajdzie:** proces biznesowy: sprzedaż; ziarnistość: 1 wiersz = 1 pozycja zamówienia.

**Proces biznesowy** to sprzedaż, czyli tabele `SalesOrderHeader` i `SalesOrderDetail`. **Ziarnistość**: jeden wiersz tabeli faktów to **jedna pozycja zamówienia**. Dzięki temu do każdego wiersza można przypisać produkt, a z pozycji zawsze łatwo zsumować dane do poziomu całego zamówienia.

Na tej ziarnistości **celowo nie sumujemy `TotalDue`**. To kwota całego zamówienia, więc przy kilku pozycjach zsumowalibyśmy ją kilka razy. Główną miarą jest `line_total`, czyli wartość pozycji.

---

### Slajd 7 – Schemat gwiazdy · ~75 s

**Na slajdzie:** diagram gwiazdy (`Sales` w środku, 5 wymiarów dookoła). Atrybutów nie czytamy, są na diagramie.

W środku jest tabela faktów **`Sales`**: 121 tysięcy wierszy. Ma klucze do wymiarów, numer zamówienia i flagę „online” jako tzw. wymiary zdegenerowane, a także miary: liczbę sztuk i wartość pozycji. Cena jednostkowa i rabat też są w tabeli, ale ich nie sumujemy, bo rabat to ułamek.

Dookoła jest **pięć wymiarów**:
- **`Calendar`**: wymiar daty wygenerowany skryptem, z rokiem, kwartałem, miesiącem i dniem tygodnia.
- **`Product`**: produkt razem z podkategorią, kategorią, modelem i **przedziałem cenowym**. Progi przedziałów są te same co w zadaniu z `CASE` na **Liście III**, tylko liczymy je raz, przy ładowaniu danych.
- **`Customer`**: klienci indywidualni i sklepy w jednej tabeli.
- **`Territory`**: terytorium, kraj i grupa regionów.
- **`Salesperson`**: handlowcy plus **techniczny wiersz z kluczem 0** dla zamówień internetowych, żeby w faktach nie było `NULL`-i.

Każdy wymiar ma **klucz zastępczy**, nadany przez nas, niezależny od identyfikatora z SQL Server.

---

### Slajd 8 – Płatek śniegu i wybór gwiazdy · ~40 s

**Na slajdzie:** diagram płatka śniegu (`Product → ProductModel`), trzy powody wyboru gwiazdy.

W wariancie płatka śniegu wydzieliliśmy model produktu do osobnej tabeli `ProductModel`. **Wybraliśmy gwiazdę**: przy analizie według modelu jest jeden JOIN zamiast dwóch, taki model lepiej współpracuje z Power BI, a powtarzanie nazwy modelu prawie nic nie kosztuje, bo ClickHouse kompresuje takie kolumny słownikowo (`LowCardinality`).

---

### Slajd 9 – Relacje i przygotowanie danych · ~50 s

**Na ekranie:** ClickHouse Cloud – lista tabel, fragment DDL `Sales`, potem zapytanie kontrolne. Na slajdzie: schemat `SQL Server → Python → CSV → ClickHouse Cloud`.

ClickHouse nie ma kluczy obcych, więc relacje istnieją tylko w modelu i **sprawdzamy je zapytaniem**: szukamy wierszy faktów bez pasującego wymiaru. Wynik to zero.

Dane wyciągnęliśmy z SQL Server skryptem w Pythonie. Skrypt czyści teksty, nadaje klucze zastępcze, generuje kalendarz i zapisuje pliki CSV, które ładujemy do ClickHouse. Liczba wierszy i suma sprzedaży, **109,8 mln**, zgadzają się z oryginalnym AdventureWorks.

<div style="page-break-after: always;"></div>

## Miłosz (6:30 – 9:30)

### Slajd 10 – Zapytania analityczne: Q1, sprzedaż w czasie · ~30 s

**Na slajdzie:** wynik Q1 (rok × kanał online/offline).

*Nie na slajd – gdyby padło pytanie, do czego nawiązuje:* Lista II, zad. 2 i 4C; Lista III, zad. 1.2.

Przygotowaliśmy sześć zapytań analitycznych. Pięć pokażę na slajdach, a jedno uruchomię na żywo. Prawie każde wraca do zadania z poprzednich list.

Pierwsze to sprzedaż według roku i kanału. Najlepszy był **2013 rok, ok. 43,6 mln** (2011 i 2014 nie są w danych pełnymi latami). Kanał offline, czyli sklepy, to mało, ale duże zamówienia, średnio ok. **20 tys.** Online to wiele małych, od 2013 średnio ok. **750**, bo przez internet zaczęto sprzedawać tanie akcesoria i odzież.

---

### Slajd 11 – Q3, najlepsi klienci · ~20 s

**Na slajdzie:** wynik Q3 (top 10 klientów).

*Nie na slajd – gdyby padło pytanie, do czego nawiązuje:* Lista III, zad. 1.3–1.4.

Cała dziesiątka najlepszych klientów to **sklepy**, zwykle po 12 zamówień. Sklepy dają ok. **73% przychodu**. Na liście III do nazwy klienta potrzebne były złączenia z `Person` i `Store`, a tu nazwa jest gotowa w wymiarze `Customer`.

---

### Slajd 12 – Q4, regiony · ~20 s

**Na slajdzie:** wynik Q4 (terytoria z udziałem w grupie).

*Nie na slajd – gdyby padło pytanie, do czego nawiązuje:* Lista II, zad. 4B.

**Ameryka Północna to ok. 72%** sprzedaży, największe terytorium to **Southwest, ok. 24 mln**. Udział w grupie liczy funkcja okna `OVER (PARTITION BY territory_group)`. Na liście II wychodziło ok. 123 mln, bo sumowaliśmy `TotalDue` z podatkiem i transportem. Tu jest ok. 110 mln z `line_total`: **inna miara, a nie błąd**.

---

### Slajd 13 – Q5, ranking produktów · ~20 s

**Na slajdzie:** wynik Q5 (top 3 produkty w każdej kategorii).

*Nie na slajd – gdyby padło pytanie, do czego nawiązuje:* Lista V, zad. 1.1.

Ranking robi `dense_rank() OVER (PARTITION BY kategoria ORDER BY przychód DESC)`. Na liście V ranking był według ceny, tu jest według faktycznej sprzedaży. W rowerach prowadzi **Mountain-200 Black (ok. 4,4 mln)**, w komponentach ramy **HL Mountain Frame**.

---

### Slajd 14 – Q6, ranking handlowców · ~20 s

**Na slajdzie:** wynik Q6 (ranking handlowców).

*Nie na slajd – gdyby padło pytanie, do czego nawiązuje:* Lista V, funkcje okna.

Ranking handlowców według przychodu, dzięki technicznemu kluczowi 0 łatwo pomijamy zamówienia online. Prowadzi **Linda Mitchell, ok. 10,4 mln** z ponad 400 zamówień.

---

### Slajd 15 – Q2 NA ŻYWO: kategorie i przedziały cenowe · ~60 s

**Na ekranie:** ClickHouse Cloud → SQL Console z wklejonym Q2. Pokazać kursorem: jeden `JOIN`, `sum(...) OVER ()`, wynik, statystyki pod wynikiem.

*Nie na slajd – gdyby padło pytanie, do czego nawiązuje:* Lista II, zad. 4A (sprzedaż według kategorii, 3 JOIN-y); Lista III, zad. 3 (`CASE` z przedziałami cenowymi).

To zapytanie uruchomię na żywo. Pytanie: które kategorie i przedziały cenowe dają najwięcej sprzedaży i zysku. Jest tu tylko **jeden JOIN**, z wymiarem produktu, a przedział cenowy jest już gotowy w wymiarze. Udział procentowy liczy funkcja okna.

*(uruchomić)*

Wynik: **rowery to 86% sprzedaży**, a same drogie rowery to **81%**. Ich szacowana marża to tylko ok. **9%**, podczas gdy akcesoria z przedziału „Regular” mają ok. **50%**. Zysk jest szacowany, bo liczymy go z bieżącego kosztu produktu. Pod wynikiem widać, że zapytanie wykonało się w ____ ms i przeczytało ____ wierszy i ____ MB danych. Teraz zobaczmy, jak to samo wygląda w oryginalnym AdventureWorks.

<div style="page-break-after: always;"></div>

## Michał (9:30 – 12:30)

### Slajd 16 – To samo zapytanie: ClickHouse vs SQL Server · ~90 s

**Na slajdzie:** oba zapytania obok siebie, pod spodem tabela:

| | AdventureWorks (SQL Server) | Gwiazda (ClickHouse) |
|---|---|---|
| Liczba JOIN-ów | 3 | 1 |
| Przedział cenowy | `CASE` (powtórzony w `GROUP BY`) | gotowa kolumna |
| Długość zapytania | 25 linii | 11 linii |
| Przeczytane dane | ____ MB | ____ MB |
| Czas po stronie serwera | ____ ms | ____ ms |

Po lewej to samo pytanie w oryginalnym AdventureWorks: **trzy JOIN-y**, żeby z pozycji zamówienia dojść do kategorii, i `CASE` z przedziałami cenowymi, który w T-SQL trzeba jeszcze powtórzyć w `GROUP BY`. Po prawej nasza wersja: **jeden JOIN**, a przedział cenowy jest gotowy. Zapytanie jest ponad dwa razy krótsze, a wynik w obu bazach jest identyczny.

Druga różnica to ilość przeczytanych danych. SQL Server czyta strony z **całymi wierszami**, czyli ____ MB. ClickHouse czyta **tylko potrzebne kolumny**, czyli ____ MB. Czas porównujemy po stronie serwera, żeby nie liczyć sieci: ____ ms w SQL Server i ____ ms w ClickHouse. Uczciwie: przy 121 tysiącach wierszy obie bazy mieszczą się w milisekundach, a bazy działają na innym sprzęcie. Przewaga ClickHouse'a wychodzi przy milionach i miliardach wierszy.

---

### Slajd 17 – Ocena według kryteriów · ~60 s

**Na slajdzie:** 5 kryteriów, przy każdym jedno zdanie.

- **Konfiguracja i obsługa:** usługa w chmurze w kilka minut, SQL w przeglądarce, nic nie trzeba instalować. Mając przygotowane pliki CSV w układzie gwiazdy, import przebiegł bez problemów.
- **Praca z danymi:** standardowy SQL, działają funkcje okna, zapytania wykonują się praktycznie natychmiast.
- **Ograniczenia:** brak kluczy obcych, więc spójność sprawdzamy sami. Kosztowne modyfikacje pojedynczych wierszy. Inny dialekt niż T-SQL.
- **Integracja z BI:** według dokumentacji jest oficjalny konektor ClickHouse w Power BI, a model gwiazdy to dokładnie to, czego Power BI oczekuje.
- **Przydatność:** świetny jako warstwa analityczna przy dużych danych. Przy bazie wielkości AdventureWorks to wręcz za duże narzędzie. Nie zastąpi bazy transakcyjnej, tylko ją uzupełnia.

---

### Slajd 18 – Wnioski · ~20 s

**Na slajdzie:** trzy wnioski + „Dziękujemy”.

Wnioski: w bazie kolumnowej model gwiazdy naprawdę upraszcza zapytania. W ClickHouse to my odpowiadamy za spójność danych, więc walidacja musi być częścią ładowania. A ziarnistość trzeba ustalić na samym początku, bo od niej zależy, czy miary da się poprawnie sumować. Dziękujemy, chętnie odpowiemy na pytania.
