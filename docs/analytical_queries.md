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
