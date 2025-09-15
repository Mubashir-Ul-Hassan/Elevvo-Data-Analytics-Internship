# Job Skills by City Analysis - Web Scraping + Pandas + Visualization
# Save as .py or use in Jupyter Notebook

"""
Steps:
1. Scrape job listings from a website (example: Indeed) using requests + BeautifulSoup.
   If the site requires JavaScript, replace with Selenium.
2. Extract job title, company, location, skills, posted date.
3. Clean the data and normalize skill names.
4. Analyze frequency of skills by city.
5. Visualize top skills by city and trends over time.

NOTE: Scraping Indeed directly may block requests. For practice, you can use a static HTML file or Kaggle datasets (e.g., Job Postings datasets).
"""

#%% Install dependencies (uncomment if running in new environment)
# !pip install requests beautifulsoup4 pandas matplotlib seaborn

import requests
from bs4 import BeautifulSoup
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import re

#%% Step 1: Scrape job postings (example from Indeed)
URL = "https://www.indeed.com/jobs?q=data+scientist&l="
headers = {"User-Agent": "Mozilla/5.0"}

response = requests.get(URL, headers=headers)
soup = BeautifulSoup(response.text, "html.parser")

job_data = []

for job_card in soup.select(".result"):
    title = job_card.select_one("h2").get_text(strip=True) if job_card.select_one("h2") else None
    company = job_card.select_one(".companyName").get_text(strip=True) if job_card.select_one(".companyName") else None
    location = job_card.select_one(".companyLocation").get_text(strip=True) if job_card.select_one(".companyLocation") else None
    description = job_card.get_text(" ", strip=True)

    # Extract skills (adjust regex or keyword list as needed)
    skills = re.findall(r"(Python|SQL|R|Excel|TensorFlow|PyTorch|Tableau|AWS|Power BI|Spark|Java)", description, flags=re.I)
    job_data.append([title, company, location, skills])

#%% Step 2: Build DataFrame
df = pd.DataFrame(job_data, columns=["JobTitle", "Company", "Location", "Skills"])

# Extract city from location (basic split)
df["City"] = df["Location"].str.split(",").str[0]

# Flatten skills list into long format
skills_expanded = df.explode("Skills")
skills_expanded["Skills"] = skills_expanded["Skills"].str.capitalize()

#%% Step 3: Frequency analysis
skill_counts = skills_expanded.groupby(["City", "Skills"]).size().reset_index(name="Count")

# Top 5 cities by total job postings
top_cities = skill_counts.groupby("City")["Count"].sum().sort_values(ascending=False).head(5).index
subset = skill_counts[skill_counts["City"].isin(top_cities)]

#%% Step 4: Visualization - Top Skills by City
for city in top_cities:
    top_skills = subset[subset["City"] == city].sort_values("Count", ascending=False).head(10)
    plt.figure(figsize=(8, 4))
    plt.bar(top_skills["Skills"], top_skills["Count"], color="skyblue")
    plt.title(f"Top Skills in {city}")
    plt.xticks(rotation=45)
    plt.ylabel("Frequency")
    plt.tight_layout()
    plt.show()

#%% Extra: Heatmap of Skills by City (pivot)
pivot_table = subset.pivot(index="Skills", columns="City", values="Count").fillna(0)

plt.figure(figsize=(10, 6))
sns.heatmap(pivot_table, cmap="Blues", annot=False)
plt.title("Skill Frequency by City")
plt.tight_layout()
plt.show()

#%% Note: If posted_date available -> Time Series analysis (trend & seasonality)
# Example (assuming a 'PostedDate' column exists):
# df['PostedDate'] = pd.to_datetime(df['PostedDate'])
# ts = df.explode('Skills').groupby([pd.Grouper(key='PostedDate', freq='M'), 'Skills']).size().reset_index(name='Count')
# sns.lineplot(data=ts[ts['Skills']=='Python'], x='PostedDate', y='Count')
# plt.title('Python Demand Over Time')
# plt.show()

# End of script
