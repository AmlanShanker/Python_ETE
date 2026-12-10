# Student Performance Analytics and Management System

Live dashboard: [Open the app](https://amlan-shanker-dashboard.streamlit.app/)

A Streamlit dashboard for exploring student results, comparing groups, and managing student records. It uses Pandas and NumPy for data processing, Matplotlib for charts, and SQLite for CRUD operations.

## Features and components

### Pandas and NumPy

- Preview the first 10 rows of the source data.
- Review dataset size, column count, missing-value count, data types, and missing values by column.
- Fill missing numeric values with column medians and missing categorical values with their most common value.
- View the mean, median, and standard deviation of exam scores.
- View the minimum and maximum hours studied.
- Adjust the score cutoff (80 by default) to count and view students scoring above it.
- View calculated study efficiency and performance level for each of the first 10 records.
  - Study efficiency is exam score divided by hours studied.
  - Performance levels are Excellent (80+), Good (60–79), and Needs improvement (below 60).

### Data exploration and visualization

- View class averages for exam score, attendance, and study hours.
- Filter records by gender, parental involvement, access to resources, motivation level, performance level, exam score range, and study-hours range.
- Review the number of matching students and their average exam score, attendance, and study hours.
- Browse the filtered records and download them as a CSV file.
- Compare average exam scores by parental involvement in a summary table.
- Explore four charts:
  - Average exam score by gender, with each gender's average shown above its bar.
  - Performance-level pie chart with percentage labels and a count legend.
  - Exam-score distribution histogram.
  - Study hours versus exam scores scatter plot.

### CRUD operations

The SQLite database section provides separate tabs to:

- **Add:** create a record with gender, age, hours studied, attendance, and exam score.
- **Browse and search:** view all records and look up a student by ID.
- **Update:** edit a selected student's gender, age, hours studied, attendance, and exam score.
- **Delete:** remove a student by ID after confirming the deletion.

The app creates `student_performance.db` and imports the starting records from `student.csv` the first time the database is initialized.

## Run locally on Windows

Python must be installed. Keep `ok.py`, `student.csv`, and `requirements.txt` together in this folder. Open PowerShell in the folder containing `ok.py`, then run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run ok.py
```

Streamlit opens the app in your browser. To stop it, return to PowerShell and press `Ctrl+C`. The SQLite database is created in the same folder; you do not need to copy it elsewhere to run the app.

## Deployment and database persistence

The live app is deployed on Streamlit Community Cloud. Its local SQLite file can support CRUD operations while the app is running, but changes may not survive an app restart or redeployment. Use a persistent hosted database if deployed changes need to be retained.
