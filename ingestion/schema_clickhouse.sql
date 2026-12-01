-- ============================================================================
-- ClickHouse DDL: AdventureWorks2014 Star Schema (OLAP)
-- Compatible with ClickHouse Cloud (auto-mapped to SharedMergeTree) & MergeTree
--
-- Note: ClickHouse does not enforce FOREIGN KEY constraints.
-- Logical relationships between Sales and dimension tables are documented
-- in column comments below and verified via queries after CSV ingestion.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS adventureworks_olap;

-- ----------------------------------------------------------------------------
-- 1. Calendar (Date Dimension: 2011-01-01 .. 2014-12-31)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS adventureworks_olap.Calendar
(
    date_key     UInt32 COMMENT 'Surrogate key (YYYYMMDD)',
    full_date    Date COMMENT 'Calendar date',
    year         UInt16 COMMENT 'Calendar year (2011..2014)',
    quarter      UInt8 COMMENT 'Calendar quarter (1..4)',
    month        UInt8 COMMENT 'Month number (1..12)',
    month_name   LowCardinality(String) COMMENT 'English month name',
    year_month   String COMMENT 'Year-Month string (YYYY-MM)',
    day_of_month UInt8 COMMENT 'Day of month (1..31)',
    day_of_week  UInt8 COMMENT 'ISO weekday (1=Monday .. 7=Sunday)',
    day_name     LowCardinality(String) COMMENT 'English weekday name',
    is_weekend   UInt8 COMMENT 'Weekend flag (1=Sat/Sun, 0=Mon..Fri)'
)
ENGINE = MergeTree()
ORDER BY date_key
COMMENT 'Date dimension generated for AdventureWorks2014 order date range';

-- ----------------------------------------------------------------------------
-- 2. Product (Denormalized Product Dimension: Product + Subcategory + Category + Model)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS adventureworks_olap.Product
(
    product_key      UInt32 COMMENT 'Surrogate key (1..N)',
    product_id       Int32 COMMENT 'Business key from Production.Product.ProductID',
    product_name     String COMMENT 'Product name',
    product_number   String COMMENT 'Product SKU / number',
    color            LowCardinality(String) COMMENT 'Product color (NoColor when NULL)',
    product_line     LowCardinality(String) COMMENT 'Road / Mountain / Touring / Standard / Other',
    `class`          LowCardinality(String) COMMENT 'High / Medium / Low / Other',
    standard_cost    Decimal(18, 4) COMMENT 'Standard cost from Production.Product',
    list_price       Decimal(18, 4) COMMENT 'List price from Production.Product',
    price_category   LowCardinality(String) COMMENT 'Inexpensive / Regular / High / Expensive',
    model_name       LowCardinality(String) COMMENT 'Model name from Production.ProductModel (NoModel when NULL)',
    subcategory_name LowCardinality(String) COMMENT 'Subcategory name (NoSubcategory when NULL)',
    category_name    LowCardinality(String) COMMENT 'Category name (NoCategory when NULL)'
)
ENGINE = MergeTree()
ORDER BY product_key
COMMENT 'Denormalized product dimension';

-- ----------------------------------------------------------------------------
-- 3. Customer (Denormalized Customer Dimension: Individual B2C & Store B2B)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS adventureworks_olap.Customer
(
    customer_key  UInt32 COMMENT 'Surrogate key (1..N)',
    customer_id   Int32 COMMENT 'Business key from Sales.Customer.CustomerID',
    customer_type LowCardinality(String) COMMENT 'Individual or Store',
    customer_name String COMMENT 'Store name or LastName, FirstName',
    first_name    String COMMENT 'Contact/customer first name (NoContact when missing)',
    last_name     String COMMENT 'Contact/customer last name (NoContact when missing)',
    store_name    String COMMENT 'Store name for B2B customers (NoStore for individuals)'
)
ENGINE = MergeTree()
ORDER BY customer_key
COMMENT 'Denormalized customer dimension (Individual + Store)';

-- ----------------------------------------------------------------------------
-- 4. Territory (Sales Territory Dimension)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS adventureworks_olap.Territory
(
    territory_key       UInt32 COMMENT 'Surrogate key (1..N)',
    territory_id        Int32 COMMENT 'Business key from Sales.SalesTerritory.TerritoryID',
    territory_name      LowCardinality(String) COMMENT 'Territory name',
    country_region_code LowCardinality(String) COMMENT 'ISO country/region code (US, CA, GB, DE, FR, AU)',
    territory_group     LowCardinality(String) COMMENT 'Territory group (North America, Europe, Pacific)'
)
ENGINE = MergeTree()
ORDER BY territory_key
COMMENT 'Sales territory / region dimension';

-- ----------------------------------------------------------------------------
-- 5. Salesperson (Sales Representative Dimension; key 0 = Online / No Salesperson)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS adventureworks_olap.Salesperson
(
    salesperson_key    UInt32 COMMENT 'Surrogate key (0=Online/No Salesperson, 1..N=Sales reps)',
    salesperson_id     Nullable(Int32) COMMENT 'Business key Sales.SalesPerson.BusinessEntityID (NULL for key 0)',
    full_name          String COMMENT 'LastName, FirstName or Online (No Salesperson)',
    first_name         String COMMENT 'First name (Online for key 0)',
    last_name          String COMMENT 'Last name (NoSalesperson for key 0)',
    assigned_territory LowCardinality(String) COMMENT 'Assigned rep territory (Unassigned / Online)',
    sales_quota        Nullable(Decimal(18, 4)) COMMENT 'Sales quota (NULL when not set)',
    bonus              Decimal(18, 4) COMMENT 'Bonus amount',
    commission_pct     Decimal(10, 4) COMMENT 'Commission percentage'
)
ENGINE = MergeTree()
ORDER BY salesperson_key
COMMENT 'Salesperson dimension with synthetic key 0 for online orders';

-- ----------------------------------------------------------------------------
-- 6. Sales (Fact Table; Grain: 1 row = 1 order line item)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS adventureworks_olap.Sales
(
    date_key              UInt32 COMMENT 'Logical FK -> Calendar.date_key',
    product_key           UInt32 COMMENT 'Logical FK -> Product.product_key',
    customer_key          UInt32 COMMENT 'Logical FK -> Customer.customer_key',
    territory_key         UInt32 COMMENT 'Logical FK -> Territory.territory_key',
    salesperson_key       UInt32 COMMENT 'Logical FK -> Salesperson.salesperson_key (0 for online orders)',
    sales_order_id        Int32 COMMENT 'Degenerate dimension: SalesOrderHeader/Detail.SalesOrderID',
    sales_order_detail_id Int32 COMMENT 'Degenerate dimension: SalesOrderDetail.SalesOrderDetailID',
    online_order_flag     UInt8 COMMENT 'Degenerate dimension: 1=Online, 0=Offline',
    order_qty             Int32 COMMENT 'Measure: quantity ordered',
    unit_price            Decimal(18, 4) COMMENT 'Measure: unit selling price',
    unit_price_discount   Decimal(18, 4) COMMENT 'Measure: unit price discount',
    line_total            Decimal(18, 6) COMMENT 'Primary additive measure: line item total revenue'
)
ENGINE = MergeTree()
ORDER BY (date_key, territory_key, product_key, sales_order_id, sales_order_detail_id)
COMMENT 'Sales fact table at order line item grain (121,317 rows from AdventureWorks2014)';
