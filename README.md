# Student Performance Analytics and Management System

Live dashboard: [Open the app](https://amlan-shanker-dashboard.streamlit.app/)

This Streamlit app explores student performance data and provides basic student-record management.

## Features

- Exam score mean, median, and standard deviation
- Minimum and maximum study hours
- Adjustable exam-score cutoff and matching student records
- Filters, summary statistics, and charts
- Add, search, update, and delete student records
- CSV download of filtered records

## Run locally on Windows

Open PowerShell in this folder and run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run ok.py
```

The app opens in your browser. Keep `student.csv` in this folder; the app uses it to initialize the SQLite database. Stop the app with `Ctrl+C` in PowerShell.

## Database note

The app creates `student_performance.db` locally. On Streamlit Community Cloud, SQLite changes may not survive an app restart or redeployment. Use a persistent hosted database if deployed CRUD changes need to be retained.
