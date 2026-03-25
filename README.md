📊 Stock Market Intelligence Dashboard

This project is a stock market analytics dashboard built using Python, SQL, and Streamlit.
I created this to practice data analysis, visualization, and building an end-to-end data project.

🚀 Live Demo

(Will be added after deployment)
https://yourname-stock-dashboard.streamlit.app

📁 Project Structure
stock_dashboard/
├── data_collection.py   # fetches stock data using yfinance
├── database_setup.py    # creates SQLite database + runs queries
├── eda_analysis.py      # generates charts and analysis
├── app.py               # Streamlit dashboard
├── run_all.py           # runs the whole pipeline
├── requirements.txt
└── data/
    ├── raw/
    ├── processed/
    └── charts/
⚙️ How to Run
1. Install dependencies
pip install -r requirements.txt
2. Run the pipeline
python run_all.py
3. Start the dashboard
streamlit run app.py
🌐 Deployment

I used Streamlit Community Cloud to deploy this project.

Steps:

Upload project to GitHub
Connect repo in Streamlit Cloud
Select app.py and deploy
📈 Features
Fetches 2 years of stock data for multiple companies
Stores and queries data using SQLite
Performs EDA (Exploratory Data Analysis)
Interactive dashboard with:
Price charts
Moving averages
Correlation analysis
Sector filtering
Generates charts and insights automatically
🔍 What I Learned
How to work with real-world financial data using APIs
Writing SQL queries for analysis
Performing EDA using pandas and visualization libraries
Building an interactive dashboard using Streamlit
Structuring a project from data collection → analysis → visualization
🛠️ Tech Stack
Python (pandas, numpy, yfinance, plotly)
SQLite (SQL queries)
Streamlit (dashboard)
GitHub (version control)
