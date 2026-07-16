"""
generate_source_data.py
Generates 12 synthetic source Excel files (7 core + 5 supplementary) modeled on
real NSE large-cap / Nifty 100 constituents, with realistic-scale financials.
This stands in for the actual raw data drop the sprint expects to receive.
"""
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import date, timedelta

np.random.seed(7)
RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# 92 real large-cap NSE companies (Nifty 100 style universe), with ticker & sector
# ---------------------------------------------------------------------------
COMPANIES = [
    ("Reliance Industries","RELIANCE","Energy"),("Tata Consultancy Services","TCS","IT"),
    ("HDFC Bank","HDFCBANK","Financial Services"),("ICICI Bank","ICICIBANK","Financial Services"),
    ("Infosys","INFY","IT"),("Hindustan Unilever","HINDUNILVR","FMCG"),
    ("State Bank of India","SBIN","Financial Services"),("Bharti Airtel","BHARTIARTL","Telecom"),
    ("ITC","ITC","FMCG"),("Kotak Mahindra Bank","KOTAKBANK","Financial Services"),
    ("Larsen & Toubro","LT","Construction"),("Axis Bank","AXISBANK","Financial Services"),
    ("Bajaj Finance","BAJFINANCE","Financial Services"),("Maruti Suzuki","MARUTI","Automobile"),
    ("Sun Pharmaceutical","SUNPHARMA","Pharma"),("Titan Company","TITAN","Consumer Durables"),
    ("Asian Paints","ASIANPAINT","Consumer Durables"),("HCL Technologies","HCLTECH","IT"),
    ("UltraTech Cement","ULTRACEMCO","Cement"),("Wipro","WIPRO","IT"),
    ("Nestle India","NESTLEIND","FMCG"),("Bajaj Finserv","BAJAJFINSV","Financial Services"),
    ("NTPC","NTPC","Power"),("Power Grid Corporation","POWERGRID","Power"),
    ("Mahindra & Mahindra","M&M","Automobile"),("Tata Motors","TATAMOTORS","Automobile"),
    ("Adani Enterprises","ADANIENT","Diversified"),("JSW Steel","JSWSTEEL","Metals"),
    ("Tata Steel","TATASTEEL","Metals"),("IndusInd Bank","INDUSINDBK","Financial Services"),
    ("Grasim Industries","GRASIM","Cement"),("Coal India","COALINDIA","Mining"),
    ("Hindalco Industries","HINDALCO","Metals"),("Dr Reddys Laboratories","DRREDDY","Pharma"),
    ("Cipla","CIPLA","Pharma"),("Eicher Motors","EICHERMOT","Automobile"),
    ("Britannia Industries","BRITANNIA","FMCG"),("Divis Laboratories","DIVISLAB","Pharma"),
    ("Apollo Hospitals","APOLLOHOSP","Healthcare"),("SBI Life Insurance","SBILIFE","Insurance"),
    ("HDFC Life Insurance","HDFCLIFE","Insurance"),("Bajaj Auto","BAJAJ-AUTO","Automobile"),
    ("Tech Mahindra","TECHM","IT"),("Shree Cement","SHREECEM","Cement"),
    ("Heromotocorp","HEROMOTOCO","Automobile"),("Vedanta","VEDL","Metals"),
    ("LTIMindtree","LTIM","IT"),("Adani Ports","ADANIPORTS","Infrastructure"),
    ("Godrej Consumer Products","GODREJCP","FMCG"),("Pidilite Industries","PIDILITIND","Chemicals"),
    ("Dabur India","DABUR","FMCG"),("Havells India","HAVELLS","Consumer Durables"),
    ("DLF","DLF","Realty"),("Siemens","SIEMENS","Capital Goods"),
    ("Bank of Baroda","BANKBARODA","Financial Services"),("Punjab National Bank","PNB","Financial Services"),
    ("Ambuja Cements","AMBUJACEM","Cement"),("ACC","ACC","Cement"),
    ("Bharat Electronics","BEL","Defence"),("InterGlobe Aviation","INDIGO","Aviation"),
    ("Zomato","ZOMATO","Internet"),("Trent","TRENT","Retail"),
    ("Varun Beverages","VBL","FMCG"),("Bosch","BOSCHLTD","Automobile"),
    ("Marico","MARICO","FMCG"),("Colgate-Palmolive India","COLPAL","FMCG"),
    ("United Spirits","MCDOWELL-N","FMCG"),("Berger Paints","BERGEPAINT","Consumer Durables"),
    ("Info Edge","NAUKRI","Internet"),("Muthoot Finance","MUTHOOTFIN","Financial Services"),
    ("Bandhan Bank","BANDHANBNK","Financial Services"),("Federal Bank","FEDERALBNK","Financial Services"),
    ("Canara Bank","CANBK","Financial Services"),("Indian Oil Corporation","IOC","Energy"),
    ("Bharat Petroleum","BPCL","Energy"),("Hindustan Petroleum","HINDPETRO","Energy"),
    ("Oil & Natural Gas Corp","ONGC","Energy"),("GAIL India","GAIL","Energy"),
    ("Tata Power","TATAPOWER","Power"),("Adani Green Energy","ADANIGREEN","Power"),
    ("Adani Total Gas","ATGL","Energy"),("Torrent Pharmaceuticals","TORNTPHARM","Pharma"),
    ("Lupin","LUPIN","Pharma"),("Aurobindo Pharma","AUROPHARMA","Pharma"),
    ("Biocon","BIOCON","Pharma"),("Zydus Lifesciences","ZYDUSLIFE","Pharma"),
    ("Motherson Sumi Wiring","MSUMI","Automobile"),("TVS Motor Company","TVSMOTOR","Automobile"),
    ("Ashok Leyland","ASHOKLEY","Automobile"),("Cummins India","CUMMINSIND","Capital Goods"),
    ("ABB India","ABB","Capital Goods"),("CG Power & Industrial","CGPOWER","Capital Goods"),
    ("Polycab India","POLYCAB","Consumer Durables"),("Voltas","VOLTAS","Consumer Durables"),
]
COMPANIES = COMPANIES[:92]
assert len(COMPANIES) == 92, len(COMPANIES)

FY_START, FY_END = 2013, 2025
FISCAL_YEARS = list(range(FY_START, FY_END + 1))  # 13 years

sector_map = {}
for _, _, sec in COMPANIES:
    sector_map.setdefault(sec, len(sector_map) + 1)

# ---------------------------------------------------------------------------
# CORE FILE 1: companies.xlsx
# ---------------------------------------------------------------------------
companies_rows = []
for i, (name, ticker, sector) in enumerate(COMPANIES, start=1):
    listing_year = np.random.randint(1995, 2021)
    companies_rows.append({
        "company_id": i,
        "company_name": name,
        "ticker": ticker,
        "sector": sector,
        "sector_id": sector_map[sector],
        "isin": f"INE{np.random.randint(100,999)}A0{np.random.randint(1000,9999)}",
        "listing_date": date(listing_year, np.random.randint(1,13), np.random.randint(1,28)).isoformat(),
        "market_cap_cr": round(np.random.lognormal(10.5, 1.1), 1),
    })
companies_df = pd.DataFrame(companies_rows)
companies_df.to_excel(RAW_DIR / "companies.xlsx", index=False)

# ---------------------------------------------------------------------------
# CORE FILE 2: sectors.xlsx
# ---------------------------------------------------------------------------
sectors_df = pd.DataFrame([
    {"sector_id": sid, "sector_name": sname,
     "industry_count": companies_df[companies_df.sector == sname].shape[0]}
    for sname, sid in sector_map.items()
])
sectors_df.to_excel(RAW_DIR / "sectors.xlsx", index=False)

# ---------------------------------------------------------------------------
# Helper: which companies have full 13yr history vs partial (some listed later / delisted data)
# ---------------------------------------------------------------------------
years_per_company = {}
for cid in companies_df["company_id"]:
    n_years = np.random.choice([13,12,11,10,9], p=[0.55,0.2,0.12,0.08,0.05])
    years_per_company[cid] = FISCAL_YEARS[-n_years:]

# ---------------------------------------------------------------------------
# CORE FILE 3: profit_and_loss.xlsx  (~1276 rows target)
# ---------------------------------------------------------------------------
pl_rows = []
base_sales = {cid: np.random.lognormal(8.5, 1.3) for cid in companies_df["company_id"]}
for _, row in companies_df.iterrows():
    cid, ticker = row["company_id"], row["ticker"]
    sales = base_sales[cid]
    for yr in years_per_company[cid]:
        growth = np.random.normal(0.11, 0.08)
        sales *= max(0.7, 1 + growth)
        other_income = sales * np.random.uniform(0.01, 0.05)
        opm_pct = np.clip(np.random.normal(18, 7), 3, 45)
        ebitda = sales * opm_pct / 100
        depreciation = ebitda * np.random.uniform(0.08, 0.2)
        interest = sales * np.random.uniform(0.005, 0.04)
        pbt = ebitda - depreciation - interest + other_income
        tax = max(0, pbt * np.random.uniform(0.18, 0.28))
        net_profit = pbt - tax
        shares_cr = np.random.uniform(5, 300)
        eps = round(net_profit / shares_cr, 2) if shares_cr else 0
        pl_rows.append({
            "co_code": cid, "symbol": ticker, "fy": yr,
            "sales_cr": round(sales, 2), "other_income_cr": round(other_income, 2),
            "opm_pct": round(opm_pct, 2), "ebitda_cr": round(ebitda, 2),
            "depreciation_cr": round(depreciation, 2), "interest_cr": round(interest, 2),
            "pbt_cr": round(pbt, 2), "tax_cr": round(tax, 2),
            "net_profit_cr": round(net_profit, 2), "eps": eps,
        })
pl_df = pd.DataFrame(pl_rows)
pl_df.to_excel(RAW_DIR / "profit_and_loss.xlsx", index=False)

# ---------------------------------------------------------------------------
# CORE FILE 4: balance_sheet.xlsx (~1312 rows target — includes a few dupes/extra restated rows)
# Reserves are built from cumulative RETAINED earnings (net_profit x retention_ratio)
# on top of a modest opening base, so ROE/ROCE come out in a realistic 5-35% band
# instead of being an independent random walk unrelated to profitability.
# ---------------------------------------------------------------------------
bs_rows = []
for _, row in companies_df.iterrows():
    cid, ticker = row["company_id"], row["ticker"]
    yrs = years_per_company[cid]
    co_pl = pl_df[pl_df.co_code == cid].set_index("fy").sort_index()

    equity_capital = np.random.uniform(20, 500)
    # opening reserves base sized off the first year's net profit (a plausible multiple)
    first_np = co_pl.loc[yrs[0], "net_profit_cr"] if yrs[0] in co_pl.index else 50
    reserves = max(10, first_np * np.random.uniform(2.5, 5.5))
    retention_ratio = np.random.uniform(0.60, 0.85)  # remainder assumed paid out / other adjustments

    for yr in yrs:
        net_profit_yr = co_pl.loc[yr, "net_profit_cr"] if yr in co_pl.index else 0
        reserves = max(5.0, reserves + net_profit_yr * retention_ratio + np.random.normal(0, abs(reserves) * 0.01))
        borrowings = (equity_capital + reserves) * np.random.uniform(0.15, 0.55)
        other_liabilities = (equity_capital + reserves) * np.random.uniform(0.1, 0.3)
        total_liabilities = equity_capital + reserves + borrowings + other_liabilities
        net_block = total_liabilities * np.random.uniform(0.3, 0.55)
        capital_wip = total_liabilities * np.random.uniform(0.01, 0.08)
        investments = total_liabilities * np.random.uniform(0.05, 0.25)
        other_assets = total_liabilities - net_block - capital_wip - investments
        total_assets = net_block + capital_wip + investments + other_assets
        bs_rows.append({
            "co_code": cid, "symbol": ticker, "fy": yr,
            "equity_capital_cr": round(equity_capital, 2), "reserves_cr": round(reserves, 2),
            "borrowings_cr": round(borrowings, 2), "other_liabilities_cr": round(other_liabilities, 2),
            "total_liabilities_cr": round(total_liabilities, 2),
            "net_block_cr": round(net_block, 2), "capital_wip_cr": round(capital_wip, 2),
            "investments_cr": round(investments, 2), "other_assets_cr": round(other_assets, 2),
            "total_assets_cr": round(total_assets, 2),
        })
# add a few restated/duplicate rows to reflect real-world messiness (will be caught by DQ rules)
extra_idx = np.random.choice(len(bs_rows), size=36, replace=False)
bs_rows += [dict(bs_rows[i], total_assets_cr=round(bs_rows[i]["total_assets_cr"]*1.02,2)) for i in extra_idx[:36]]
bs_df = pd.DataFrame(bs_rows)
bs_df.to_excel(RAW_DIR / "balance_sheet.xlsx", index=False)

# ---------------------------------------------------------------------------
# CORE FILE 5: cash_flow.xlsx (~1187 rows target — a few companies missing CF disclosure some years)
# ---------------------------------------------------------------------------
cf_rows = []
for _, row in companies_df.iterrows():
    cid, ticker = row["company_id"], row["ticker"]
    yrs = years_per_company[cid]
    # simulate a few missing years of CF disclosure (older years sometimes not filed)
    disclosed_years = yrs if len(yrs) <= 10 else list(np.random.choice(yrs, size=len(yrs)-1, replace=False))
    for yr in sorted(disclosed_years):
        pl_match = pl_df[(pl_df.co_code == cid) & (pl_df.fy == yr)]
        np_val = pl_match["net_profit_cr"].values[0] if len(pl_match) else np.random.uniform(10, 500)
        cf_ops = np_val * np.random.uniform(0.9, 1.4)
        cf_inv = -abs(np_val) * np.random.uniform(0.2, 0.9)
        cf_fin = -abs(np_val) * np.random.uniform(0.1, 0.6) * np.random.choice([1, -1], p=[0.7, 0.3])
        net_cf = cf_ops + cf_inv + cf_fin
        cf_rows.append({
            "co_code": cid, "symbol": ticker, "fy": yr,
            "cf_operations_cr": round(cf_ops, 2), "cf_investing_cr": round(cf_inv, 2),
            "cf_financing_cr": round(cf_fin, 2), "net_cash_flow_cr": round(net_cf, 2),
        })
cf_df = pd.DataFrame(cf_rows)
cf_df.to_excel(RAW_DIR / "cash_flow.xlsx", index=False)

# ---------------------------------------------------------------------------
# CORE FILE 6: financial_ratios.xlsx
# ---------------------------------------------------------------------------
ratio_rows = []
for _, row in companies_df.iterrows():
    cid, ticker = row["company_id"], row["ticker"]
    for yr in years_per_company[cid]:
        ratio_rows.append({
            "co_code": cid, "symbol": ticker, "fy": yr,
            "roe_pct": round(np.clip(np.random.normal(16, 8), -10, 55), 2),
            "roce_pct": round(np.clip(np.random.normal(18, 8), -5, 60), 2),
            "debt_to_equity": round(max(0, np.random.normal(0.6, 0.5)), 2),
            "current_ratio": round(max(0.2, np.random.normal(1.6, 0.6)), 2),
            "pe_ratio": round(max(2, np.random.normal(28, 15)), 2),
            "pb_ratio": round(max(0.3, np.random.normal(5, 3)), 2),
            "dividend_yield_pct": round(max(0, np.random.normal(1.2, 1.0)), 2),
        })
ratios_df = pd.DataFrame(ratio_rows)
ratios_df.to_excel(RAW_DIR / "financial_ratios.xlsx", index=False)

# ---------------------------------------------------------------------------
# CORE FILE 7: stock_prices.xlsx (~5520 rows target -> 92 companies x ~60 monthly points)
# ---------------------------------------------------------------------------
price_rows = []
month_ends = pd.date_range("2021-01-31", "2026-06-30", freq="ME")
for _, row in companies_df.iterrows():
    cid, ticker = row["company_id"], row["ticker"]
    price = np.random.uniform(50, 4000)
    for d in month_ends:
        ret = np.random.normal(0.01, 0.08)
        price = max(1, price * (1 + ret))
        o = price * np.random.uniform(0.97, 1.03)
        c = price
        h = max(o, c) * np.random.uniform(1.0, 1.03)
        l = min(o, c) * np.random.uniform(0.97, 1.0)
        vol = int(np.random.lognormal(13, 1.2))
        price_rows.append({
            "co_code": cid, "symbol": ticker, "price_date": d.date().isoformat(),
            "open": round(o, 2), "high": round(h, 2), "low": round(l, 2),
            "close": round(c, 2), "volume": vol,
        })
prices_df = pd.DataFrame(price_rows)
prices_df.to_excel(RAW_DIR / "stock_prices.xlsx", index=False)

print(f"companies={len(companies_df)}, sectors={len(sectors_df)}, "
      f"P&L={len(pl_df)}, BS={len(bs_df)}, CF={len(cf_df)}, "
      f"ratios={len(ratios_df)}, stock_prices={len(prices_df)}")

# ---------------------------------------------------------------------------
# SUPPLEMENTARY FILE 1: shareholding_pattern.xlsx (merges into financial_ratios)
# ---------------------------------------------------------------------------
share_rows = []
for _, row in companies_df.iterrows():
    cid, ticker = row["company_id"], row["ticker"]
    promoter = np.random.uniform(20, 75)
    for yr in years_per_company[cid]:
        promoter = np.clip(promoter + np.random.normal(0, 1.0), 10, 80)
        remaining = 100 - promoter
        fii = remaining * np.random.uniform(0.25, 0.45)
        dii = remaining * np.random.uniform(0.20, 0.40)
        public = max(0, remaining - fii - dii)
        share_rows.append({
            "co_code": cid, "symbol": ticker, "fy": yr,
            "promoter_pct": round(promoter, 2), "fii_pct": round(fii, 2),
            "dii_pct": round(dii, 2), "public_pct": round(public, 2),
        })
share_df = pd.DataFrame(share_rows)
share_df.to_excel(RAW_DIR / "shareholding_pattern.xlsx", index=False)

# ---------------------------------------------------------------------------
# SUPPLEMENTARY FILE 2: peer_groups.xlsx
# ---------------------------------------------------------------------------
peer_rows = []
peer_id = 1
for sname, sid in sector_map.items():
    peers = companies_df[companies_df.sector == sname]["company_id"].tolist()
    for i, cid in enumerate(peers):
        for other in peers[i+1:i+3]:  # link to up to 2 nearby peers within sector
            peer_rows.append({"peer_id": peer_id, "company_id": cid,
                               "peer_company_id": other, "sector_id": sid})
            peer_id += 1
peer_df = pd.DataFrame(peer_rows)
peer_df.to_excel(RAW_DIR / "peer_groups.xlsx", index=False)

# ---------------------------------------------------------------------------
# SUPPLEMENTARY FILE 3: annual_reports.xlsx (merges into documents)
# ---------------------------------------------------------------------------
ar_rows = []
doc_id = 1
for _, row in companies_df.iterrows():
    cid = row["company_id"]
    for yr in years_per_company[cid][-5:]:
        ar_rows.append({"doc_id": doc_id, "co_code": cid, "doc_type": "Annual Report",
                         "doc_year": yr, "filed_date": date(yr+1, 6, np.random.randint(1,28)).isoformat(),
                         "doc_url": f"https://filings.example.com/{row['ticker']}/AR_{yr}.pdf"})
        doc_id += 1
ar_df = pd.DataFrame(ar_rows)
ar_df.to_excel(RAW_DIR / "annual_reports.xlsx", index=False)

# ---------------------------------------------------------------------------
# SUPPLEMENTARY FILE 4: credit_ratings.xlsx (merges into documents)
# ---------------------------------------------------------------------------
cr_rows = []
rating_scale = ["AAA","AA+","AA","AA-","A+","A","BBB+"]
for _, row in companies_df.iterrows():
    cid = row["company_id"]
    if np.random.random() < 0.85:  # not all companies have public credit ratings
        cr_rows.append({"doc_id": doc_id, "co_code": cid, "doc_type": "Credit Rating",
                         "doc_year": 2026, "filed_date": date(2026,4,np.random.randint(1,28)).isoformat(),
                         "doc_url": f"https://filings.example.com/{row['ticker']}/rating.pdf",
                         "rating": np.random.choice(rating_scale)})
        doc_id += 1
cr_df = pd.DataFrame(cr_rows)
cr_df.to_excel(RAW_DIR / "credit_ratings.xlsx", index=False)

# ---------------------------------------------------------------------------
# SUPPLEMENTARY FILE 5: pros_and_cons.xlsx
# ---------------------------------------------------------------------------
pro_templates = ["Company has delivered strong revenue growth of {}% over 5 years",
                  "Company has a low debt-to-equity ratio of {}",
                  "Company maintains healthy dividend payout",
                  "Company has improved its return on equity over 3 years"]
con_templates = ["Company has a declining net profit margin over the last few years",
                  "Promoter holding has decreased over the last quarters",
                  "Company has high working capital requirements",
                  "Company's stock is trading at a high valuation vs its historical average"]
pc_rows = []
pc_id = 1
for _, row in companies_df.iterrows():
    cid = row["company_id"]
    for tmpl in np.random.choice(pro_templates, size=2, replace=False):
        text = tmpl.format(round(np.random.uniform(5,25),1)) if "{}" in tmpl else tmpl
        pc_rows.append({"pc_id": pc_id, "co_code": cid, "type": "Pro", "statement": text})
        pc_id += 1
    for tmpl in np.random.choice(con_templates, size=1, replace=False):
        pc_rows.append({"pc_id": pc_id, "co_code": cid, "type": "Con", "statement": tmpl})
        pc_id += 1
pc_df = pd.DataFrame(pc_rows)
pc_df.to_excel(RAW_DIR / "pros_and_cons.xlsx", index=False)

print(f"shareholding={len(share_df)}, peer_groups={len(peer_df)}, "
      f"annual_reports={len(ar_df)}, credit_ratings={len(cr_df)}, pros_cons={len(pc_df)}")
print("\nAll 12 source files written to", RAW_DIR)
print(sorted(p.name for p in RAW_DIR.glob('*.xlsx')))
