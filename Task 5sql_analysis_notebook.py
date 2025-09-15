# Chinook SQL Analysis - Jupyter-friendly Python script
# Save this file as a .py and open in Jupyter, or paste into a notebook cell-by-cell.

"""
Instructions:
1. Download the Chinook SQLite database (chinnook.db) from Kaggle (search: Chinook Database) or from any public source.
   Example (run locally in terminal or a notebook cell):
     pip install kaggle
     mkdir -p data && cd data
     kaggle datasets download -d mchirico/chinook-database --unzip
   After unzipping you'll have a file like Chinook_Sqlite.sqlite or Chinook_Sqlite.sqlite3.

2. Move the SQLite file into the `data/` folder and set DB_PATH below.

3. Run this notebook/script in a Jupyter environment.

What this script does:
- Connects to the Chinook SQLite DB
- Runs SQL queries that use window functions, joins, and aggregations
- Loads results into pandas DataFrames
- Produces basic visualizations using matplotlib

Note: SQLite supports window functions in modern versions. If your SQLite is older, consider using DuckDB, Postgres, or upgrading SQLite.
"""

#%% Install dependencies (uncomment to run in a new environment)
# !pip install pandas matplotlib sqlalchemy

import os
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
from textwrap import dedent

#%% User configuration
DB_PATH = "Chinook_Sqlite.sqlite"  # <- update this path to your local Chinook DB file

if not os.path.exists(DB_PATH):
    raise FileNotFoundError(f"Database not found at {DB_PATH}. Please download and set DB_PATH.")

#%% Helper: run SQL and return DataFrame
def run_sql(sql: str, params=None):
    with sqlite3.connect(DB_PATH) as conn:
        df = pd.read_sql_query(sql, conn, params=params)
    return df

#%% 1) Top-selling Tracks using window function (RANK)
sql_top_tracks = dedent("""
SELECT
  t.TrackId,
  t.Name AS TrackName,
  ar.Name AS Artist,
  g.Name AS Genre,
  SUM(ii.Quantity) AS TotalQuantity,
  SUM(ii.UnitPrice * ii.Quantity) AS TotalRevenue,
  RANK() OVER (ORDER BY SUM(ii.Quantity) DESC) AS QtyRank
FROM invoice_items ii
JOIN tracks t ON ii.TrackId = t.TrackId
LEFT JOIN albums al ON t.AlbumId = al.AlbumId
LEFT JOIN artists ar ON al.ArtistId = ar.ArtistId
LEFT JOIN genres g ON t.GenreId = g.GenreId
GROUP BY t.TrackId
ORDER BY TotalQuantity DESC
LIMIT 20;
""")

top_tracks = run_sql(sql_top_tracks)
print("Top 20 Tracks by Quantity Sold")
print(top_tracks.head())

#%% 2) Top-selling Albums by revenue (ROW_NUMBER)
sql_top_albums = dedent("""
SELECT
  al.AlbumId,
  al.Title AS AlbumTitle,
  ar.Name AS Artist,
  SUM(ii.UnitPrice * ii.Quantity) AS AlbumRevenue,
  ROW_NUMBER() OVER (ORDER BY SUM(ii.UnitPrice * ii.Quantity) DESC) AS RevenueRank
FROM invoice_items ii
JOIN tracks t ON ii.TrackId = t.TrackId
JOIN albums al ON t.AlbumId = al.AlbumId
JOIN artists ar ON al.ArtistId = ar.ArtistId
GROUP BY al.AlbumId
ORDER BY AlbumRevenue DESC
LIMIT 15;
""")

top_albums = run_sql(sql_top_albums)
print('\nTop Albums by Revenue')
print(top_albums.head())

#%% 3) Revenue per Country (region-level aggregation)
sql_revenue_country = dedent("""
SELECT
  c.Country,
  COUNT(DISTINCT c.CustomerId) AS NumCustomers,
  SUM(i.Total) AS Revenue
FROM invoices i
JOIN customers c ON i.CustomerId = c.CustomerId
GROUP BY c.Country
ORDER BY Revenue DESC;
""")

revenue_country = run_sql(sql_revenue_country)
print('\nRevenue by Country')
print(revenue_country.head())

#%% 4) Monthly Revenue Trend
sql_monthly = dedent("""
SELECT
  STRFTIME('%Y-%m', InvoiceDate) AS YearMonth,
  COUNT(InvoiceId) AS NumInvoices,
  SUM(Total) AS Revenue
FROM invoices
GROUP BY YearMonth
ORDER BY YearMonth;
""")

monthly = run_sql(sql_monthly)
print('\nMonthly Revenue')
print(monthly.head())

#%% 5) Revenue by Genre (use join + aggregation + RANK)
sql_genre_rank = dedent("""
SELECT
  g.GenreId,
  g.Name AS Genre,
  SUM(ii.UnitPrice * ii.Quantity) AS Revenue,
  RANK() OVER (ORDER BY SUM(ii.UnitPrice * ii.Quantity) DESC) AS RevenueRank
FROM invoice_items ii
JOIN tracks t ON ii.TrackId = t.TrackId
JOIN genres g ON t.GenreId = g.GenreId
GROUP BY g.GenreId
ORDER BY Revenue DESC;
""")

genre_rank = run_sql(sql_genre_rank)
print('\nRevenue by Genre')
print(genre_rank.head())

#%% 6) Top Customers by Lifetime Value (LTV)
sql_top_customers = dedent("""
SELECT
  c.CustomerId,
  c.FirstName || ' ' || c.LastName AS CustomerName,
  c.Email,
  c.Country,
  SUM(i.Total) AS LifetimeValue,
  RANK() OVER (ORDER BY SUM(i.Total) DESC) AS LTVRank
FROM invoices i
JOIN customers c ON i.CustomerId = c.CustomerId
GROUP BY c.CustomerId
ORDER BY LifetimeValue DESC
LIMIT 20;
""")

top_customers = run_sql(sql_top_customers)
print('\nTop Customers by LTV')
print(top_customers.head())

#%% Visualizations - configure plots
plt.rcParams.update({"figure.figsize": (10, 5), "font.size": 10})

# Top tracks bar chart by quantity
fig1, ax1 = plt.subplots()
ax1.barh(top_tracks['TrackName'].iloc[::-1], top_tracks['TotalQuantity'].iloc[::-1])
ax1.set_title('Top 20 Tracks by Quantity Sold')
ax1.set_xlabel('Quantity Sold')
plt.tight_layout()
plt.show()

# Revenue by country - top 10
fig2, ax2 = plt.subplots()
top_countries = revenue_country.head(10)
ax2.bar(top_countries['Country'], top_countries['Revenue'])
ax2.set_title('Top 10 Countries by Revenue')
ax2.set_ylabel('Revenue')
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()

# Monthly revenue trend
fig3, ax3 = plt.subplots()
ax3.plot(monthly['YearMonth'], monthly['Revenue'], marker='o')
ax3.set_title('Monthly Revenue Trend')
ax3.set_xlabel('Month')
ax3.set_ylabel('Revenue')
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()

#%% Extra: Example business logic - refund/returns filter (if there were negative totals)
# Some datasets have refunds or negative lines. Here's how to exclude negative invoice totals.
sql_clean_monthly = dedent("""
SELECT
  STRFTIME('%Y-%m', InvoiceDate) AS YearMonth,
  SUM(Total) AS Revenue
FROM invoices
WHERE Total > 0
GROUP BY YearMonth
ORDER BY YearMonth;
""")

clean_monthly = run_sql(sql_clean_monthly)

#%% Save results to CSV (optional)
OUT_DIR = 'outputs'
os.makedirs(OUT_DIR, exist_ok=True)

top_tracks.to_csv(os.path.join(OUT_DIR, 'top_tracks.csv'), index=False)
top_albums.to_csv(os.path.join(OUT_DIR, 'top_albums.csv'), index=False)
revenue_country.to_csv(os.path.join(OUT_DIR, 'revenue_country.csv'), index=False)
monthly.to_csv(os.path.join(OUT_DIR, 'monthly_revenue.csv'), index=False)

print(f"Results exported to {OUT_DIR}/")

#%% Final summary printed
print('\nSummary:')
print(f"- Top track by quantity: {top_tracks.loc[0,'TrackName']} (Qty: {int(top_tracks.loc[0,'TotalQuantity'])})")
print(f"- Top album by revenue: {top_albums.loc[0,'AlbumTitle']} (Revenue: {top_albums.loc[0,'AlbumRevenue']:.2f})")
print(f"- Top country by revenue: {revenue_country.loc[0,'Country']} (Revenue: {revenue_country.loc[0,'Revenue']:.2f})")
print(f"- Date range: {monthly['YearMonth'].min()} to {monthly['YearMonth'].max()}")

# End of script
