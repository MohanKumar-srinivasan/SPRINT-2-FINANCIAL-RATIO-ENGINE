-- schema.sql
-- Nifty100 Data Foundation — Sprint 1
-- 10-table SQLite schema with enforced PK/FK integrity (PRAGMA foreign_keys = ON)

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS pros_and_cons;
DROP TABLE IF EXISTS documents;
DROP TABLE IF EXISTS peer_groups;
DROP TABLE IF EXISTS stock_prices;
DROP TABLE IF EXISTS financial_ratios;
DROP TABLE IF EXISTS cash_flow;
DROP TABLE IF EXISTS balance_sheet;
DROP TABLE IF EXISTS profit_and_loss;
DROP TABLE IF EXISTS companies;
DROP TABLE IF EXISTS sectors;

-- ------------------------------------------------------------------
-- Dimension: sectors
-- ------------------------------------------------------------------
CREATE TABLE sectors (
    sector_id       INTEGER PRIMARY KEY,
    sector_name     TEXT NOT NULL UNIQUE,
    industry_count  INTEGER
);

-- ------------------------------------------------------------------
-- Dimension: companies
-- ------------------------------------------------------------------
CREATE TABLE companies (
    company_id      INTEGER PRIMARY KEY,
    company_name    TEXT NOT NULL,
    ticker          TEXT NOT NULL UNIQUE,
    sector_id       INTEGER NOT NULL,
    isin            TEXT,
    listing_date    TEXT,
    market_cap_cr   REAL,
    FOREIGN KEY (sector_id) REFERENCES sectors(sector_id)
);

-- ------------------------------------------------------------------
-- Fact: profit_and_loss  (grain: company x fiscal_year)
-- ------------------------------------------------------------------
CREATE TABLE profit_and_loss (
    company_id       INTEGER NOT NULL,
    fiscal_year      INTEGER NOT NULL,
    sales_cr         REAL,
    other_income_cr  REAL,
    opm_pct          REAL,
    ebitda_cr        REAL,
    depreciation_cr  REAL,
    interest_cr      REAL,
    pbt_cr           REAL,
    tax_cr           REAL,
    net_profit_cr    REAL,
    eps              REAL,
    PRIMARY KEY (company_id, fiscal_year),
    FOREIGN KEY (company_id) REFERENCES companies(company_id)
);

-- ------------------------------------------------------------------
-- Fact: balance_sheet  (grain: company x fiscal_year)
-- ------------------------------------------------------------------
CREATE TABLE balance_sheet (
    company_id            INTEGER NOT NULL,
    fiscal_year           INTEGER NOT NULL,
    equity_capital_cr     REAL,
    reserves_cr           REAL,
    borrowings_cr         REAL,
    other_liabilities_cr  REAL,
    total_liabilities_cr  REAL,
    net_block_cr          REAL,
    capital_wip_cr        REAL,
    investments_cr        REAL,
    other_assets_cr       REAL,
    total_assets_cr       REAL,
    PRIMARY KEY (company_id, fiscal_year),
    FOREIGN KEY (company_id) REFERENCES companies(company_id)
);

-- ------------------------------------------------------------------
-- Fact: cash_flow  (grain: company x fiscal_year)
-- ------------------------------------------------------------------
CREATE TABLE cash_flow (
    company_id        INTEGER NOT NULL,
    fiscal_year       INTEGER NOT NULL,
    cf_operations_cr  REAL,
    cf_investing_cr   REAL,
    cf_financing_cr   REAL,
    net_cash_flow_cr  REAL,
    PRIMARY KEY (company_id, fiscal_year),
    FOREIGN KEY (company_id) REFERENCES companies(company_id)
);

-- ------------------------------------------------------------------
-- Fact: financial_ratios  (grain: company x fiscal_year)
-- merges core financial_ratios.xlsx + supplementary shareholding_pattern.xlsx
-- ------------------------------------------------------------------
CREATE TABLE financial_ratios (
    company_id           INTEGER NOT NULL,
    fiscal_year          INTEGER NOT NULL,
    roe_pct              REAL,
    roce_pct             REAL,
    debt_to_equity       REAL,
    current_ratio        REAL,
    pe_ratio              REAL,
    pb_ratio              REAL,
    dividend_yield_pct   REAL,
    promoter_pct         REAL,
    fii_pct              REAL,
    dii_pct              REAL,
    public_pct           REAL,
    PRIMARY KEY (company_id, fiscal_year),
    FOREIGN KEY (company_id) REFERENCES companies(company_id)
);

-- ------------------------------------------------------------------
-- Fact: stock_prices  (grain: company x price_date)
-- ------------------------------------------------------------------
CREATE TABLE stock_prices (
    company_id   INTEGER NOT NULL,
    price_date   TEXT NOT NULL,
    open         REAL,
    high         REAL,
    low          REAL,
    close        REAL,
    volume       INTEGER,
    PRIMARY KEY (company_id, price_date),
    FOREIGN KEY (company_id) REFERENCES companies(company_id)
);

-- ------------------------------------------------------------------
-- Fact/mapping: peer_groups
-- ------------------------------------------------------------------
CREATE TABLE peer_groups (
    peer_id           INTEGER PRIMARY KEY,
    company_id        INTEGER NOT NULL,
    peer_company_id   INTEGER NOT NULL,
    sector_id         INTEGER NOT NULL,
    FOREIGN KEY (company_id) REFERENCES companies(company_id),
    FOREIGN KEY (peer_company_id) REFERENCES companies(company_id),
    FOREIGN KEY (sector_id) REFERENCES sectors(sector_id)
);

-- ------------------------------------------------------------------
-- Fact: documents  (merges annual_reports.xlsx + credit_ratings.xlsx)
-- ------------------------------------------------------------------
CREATE TABLE documents (
    doc_id       INTEGER PRIMARY KEY,
    company_id   INTEGER NOT NULL,
    doc_type     TEXT NOT NULL,
    doc_year     INTEGER,
    filed_date   TEXT,
    doc_url      TEXT,
    rating       TEXT,
    FOREIGN KEY (company_id) REFERENCES companies(company_id)
);

-- ------------------------------------------------------------------
-- Fact: pros_and_cons
-- ------------------------------------------------------------------
CREATE TABLE pros_and_cons (
    pc_id        INTEGER PRIMARY KEY,
    company_id   INTEGER NOT NULL,
    type         TEXT NOT NULL CHECK (type IN ('Pro','Con')),
    statement    TEXT NOT NULL,
    FOREIGN KEY (company_id) REFERENCES companies(company_id)
);

-- ------------------------------------------------------------------
-- Indexes to support common query patterns
-- ------------------------------------------------------------------
CREATE INDEX idx_pl_company ON profit_and_loss(company_id);
CREATE INDEX idx_bs_company ON balance_sheet(company_id);
CREATE INDEX idx_cf_company ON cash_flow(company_id);
CREATE INDEX idx_ratios_company ON financial_ratios(company_id);
CREATE INDEX idx_prices_company ON stock_prices(company_id);
CREATE INDEX idx_peer_company ON peer_groups(company_id);
CREATE INDEX idx_docs_company ON documents(company_id);
CREATE INDEX idx_pc_company ON pros_and_cons(company_id);
