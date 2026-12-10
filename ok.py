import sqlite3
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st


st.set_page_config(page_title="ETE Dashboard", layout="wide")
st.title("Student Performance Analytics and Management System")
st.caption("Review the class results, compare groups, or manage individual student records.")

DATABASE = "student_performance.db"
df = pd.read_csv("student.csv")
source_df = df.copy()
DATA_COLUMNS = df.columns.tolist()


def initialize_database(data):
    column_definitions = [
        f'"{column}" {"INTEGER" if pd.api.types.is_numeric_dtype(data[column]) else "TEXT"}'
        for column in DATA_COLUMNS
    ]
    connection = sqlite3.connect(DATABASE)
    try:
        with connection:
            connection.execute(
                f'CREATE TABLE IF NOT EXISTS student (Student_ID INTEGER PRIMARY KEY AUTOINCREMENT, Age INTEGER, {", ".join(column_definitions)})'
            )
            connection.execute(
                "CREATE TABLE IF NOT EXISTS app_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
            )
            imported = connection.execute(
                "SELECT value FROM app_meta WHERE key = ?",
                ("csv_imported",),
            ).fetchone()
            if imported is None:
                insert_columns = ["Age"] + DATA_COLUMNS
                placeholders = ", ".join(["?"] * len(insert_columns))
                quoted_columns = ", ".join(f'"{column}"' for column in insert_columns)
                insert_sql = (
                    f"INSERT INTO student ({quoted_columns}) VALUES ({placeholders})"
                )
                records = data.astype(object).where(pd.notna(data), None).to_dict("records")
                connection.executemany(
                    insert_sql,
                    [(None, *(record[column] for column in DATA_COLUMNS)) for record in records],
                )
                connection.execute(
                    "INSERT INTO app_meta (key, value) VALUES (?, ?)",
                    ("csv_imported", "true"),
                )
    finally:
        connection.close()


def read_students():
    connection = sqlite3.connect(DATABASE)
    try:
        return pd.read_sql_query(
            "SELECT * FROM student ORDER BY Student_ID",
            connection,
        )
    finally:
        connection.close()


def search_student(student_id):
    connection = sqlite3.connect(DATABASE)
    try:
        return pd.read_sql_query(
            "SELECT * FROM student WHERE Student_ID = ?",
            connection,
            params=(student_id,),
        )
    finally:
        connection.close()


def insert_student(age, values):
    columns = ["Age"] + DATA_COLUMNS
    quoted_columns = ", ".join(f'"{column}"' for column in columns)
    placeholders = ", ".join(["?"] * len(columns))
    connection = sqlite3.connect(DATABASE)
    try:
        with connection:
            connection.execute(
                f"INSERT INTO student ({quoted_columns}) VALUES ({placeholders})",
                [age] + [values.get(column) for column in DATA_COLUMNS],
            )
    finally:
        connection.close()


def update_student(student_id, age, gender, hours_studied, attendance, exam_score):
    connection = sqlite3.connect(DATABASE)
    try:
        with connection:
            cursor = connection.execute(
                "UPDATE student SET Age = ?, Gender = ?, Hours_Studied = ?, Attendance = ?, Exam_Score = ? WHERE Student_ID = ?",
                (age, gender, hours_studied, attendance, exam_score, student_id),
            )
            return cursor.rowcount
    finally:
        connection.close()


def delete_student(student_id):
    connection = sqlite3.connect(DATABASE)
    try:
        with connection:
            cursor = connection.execute(
                "DELETE FROM student WHERE Student_ID = ?",
                (student_id,),
            )
            return cursor.rowcount
    finally:
        connection.close()

numeric_columns = df.select_dtypes(include=np.number).columns
categorical_columns = df.select_dtypes(exclude=np.number).columns
df[numeric_columns] = df[numeric_columns].fillna(df[numeric_columns].median())
for column in categorical_columns:
    if df[column].isna().any():
        df[column] = df[column].fillna(df[column].mode().iloc[0])

initialize_database(df)
df = read_students()
df[categorical_columns] = df[categorical_columns].fillna("Unknown")

df["Study_Efficiency"] = np.divide(
    df["Exam_Score"],
    df["Hours_Studied"],
    out=np.full(len(df), np.nan, dtype=float),
    where=df["Hours_Studied"].to_numpy() != 0,
)
df["Performance_Level"] = np.select(
    [df["Exam_Score"] >= 80, df["Exam_Score"] >= 60],
    ["Excellent", "Good"],
    default="Needs improvement",
)

data_tab, visualization_tab, crud_section_tab = st.tabs(
    ["Pandas and NumPy", "Data Exploration and Visualization", "CRUD Operations"]
)

with data_tab:
    st.subheader("First 10 records")
    st.dataframe(source_df.head(10), use_container_width=True)

    st.subheader("Dataset overview")
    st.caption(
        f"{len(source_df):,} records · {len(source_df.columns)} columns · "
        f"{int(source_df.isna().sum().sum()):,} missing values"
    )
    with st.expander("Column data types"):
        st.dataframe(
            source_df.dtypes.astype(str).rename("Data type").to_frame(),
            use_container_width=True,
        )

    st.subheader("Missing values")
    missing_values = source_df.isna().sum()
    st.dataframe(
        missing_values.rename("Missing values").to_frame().query("`Missing values` > 0"),
        use_container_width=True,
    )

    st.subheader("Exam and study statistics")
    exam_scores = df["Exam_Score"].to_numpy()
    hours_studied = df["Hours_Studied"].to_numpy()
    if exam_scores.size:
        metric_columns = st.columns(5)
        metric_columns[0].metric("Mean exam score", f"{np.mean(exam_scores):.2f}")
        metric_columns[1].metric("Median exam score", f"{np.median(exam_scores):.2f}")
        metric_columns[2].metric("Exam score std. deviation", f"{np.std(exam_scores):.2f}")
        metric_columns[3].metric("Minimum study hours", f"{np.min(hours_studied):.0f}")
        metric_columns[4].metric("Maximum study hours", f"{np.max(hours_studied):.0f}")
        score_cutoff = st.slider(
            "Count students scoring above",
            min_value=0,
            max_value=100,
            value=80,
        )
        students_above_cutoff = df[df["Exam_Score"] > score_cutoff]
        st.metric(
            f"Students scoring above {score_cutoff}",
            f"{len(students_above_cutoff):,}",
        )
        with st.expander("View those students"):
            st.dataframe(
                students_above_cutoff[["Student_ID", "Exam_Score", "Hours_Studied"]],
                use_container_width=True,
                hide_index=True,
            )
    else:
        st.info("No student records are currently in the database.")

    st.subheader("Calculated fields")
    st.dataframe(
        df[["Student_ID", "Hours_Studied", "Exam_Score", "Study_Efficiency", "Performance_Level"]].head(10),
        use_container_width=True,
    )

with visualization_tab:
    st.subheader("Overall student statistics")
    if not df.empty:
        stats_columns = st.columns(3)
        stats_columns[0].metric("Average exam score", f"{df['Exam_Score'].mean():.2f}")
        stats_columns[1].metric("Average attendance", f"{df['Attendance'].mean():.2f}%")
        stats_columns[2].metric("Average study hours", f"{df['Hours_Studied'].mean():.2f}")

    st.subheader("Filter students")
    filter_columns = st.columns(4)
    filter_options = {
        "Gender": filter_columns[0].multiselect(
            "Gender", sorted(df["Gender"].unique()), default=sorted(df["Gender"].unique())
        ),
        "Parental_Involvement": filter_columns[1].multiselect(
            "Parental Involvement",
            sorted(df["Parental_Involvement"].unique()),
            default=sorted(df["Parental_Involvement"].unique()),
        ),
        "Access_to_Resources": filter_columns[2].multiselect(
            "Access to Resources",
            sorted(df["Access_to_Resources"].unique()),
            default=sorted(df["Access_to_Resources"].unique()),
        ),
        "Motivation_Level": filter_columns[3].multiselect(
            "Motivation Level",
            sorted(df["Motivation_Level"].unique()),
            default=sorted(df["Motivation_Level"].unique()),
        ),
    }

    range_columns = st.columns(3)
    performance_options = ["Excellent", "Good", "Needs improvement"]
    performance_selection = range_columns[2].multiselect(
        "Performance level",
        performance_options,
        default=performance_options,
    )
    if not df.empty:
        score_min = int(df["Exam_Score"].min())
        score_max = int(df["Exam_Score"].max())
        hours_min = int(df["Hours_Studied"].min())
        hours_max = int(df["Hours_Studied"].max())
        score_range = (
            range_columns[0].slider(
                "Exam score range",
                min_value=score_min,
                max_value=score_max,
                value=(score_min, score_max),
            )
            if score_min < score_max
            else (score_min, score_max)
        )
        hours_range = (
            range_columns[1].slider(
                "Study hours range",
                min_value=hours_min,
                max_value=hours_max,
                value=(hours_min, hours_max),
            )
            if hours_min < hours_max
            else (hours_min, hours_max)
        )

    filtered_df = df.copy()
    for column, selections in filter_options.items():
        filtered_df = filtered_df[filtered_df[column].isin(selections)]
    filtered_df = filtered_df[
        filtered_df["Performance_Level"].isin(performance_selection)
    ]
    if not df.empty:
        filtered_df = filtered_df[
            filtered_df["Exam_Score"].between(score_range[0], score_range[1])
            & filtered_df["Hours_Studied"].between(hours_range[0], hours_range[1])
        ]

    st.subheader("Selected student summary")
    if not filtered_df.empty:
        summary_columns = st.columns(4)
        summary_columns[0].metric("Matching students", f"{len(filtered_df):,}")
        summary_columns[1].metric(
            "Average exam score", f"{filtered_df['Exam_Score'].mean():.2f}"
        )
        summary_columns[2].metric(
            "Average attendance", f"{filtered_df['Attendance'].mean():.2f}%"
        )
        summary_columns[3].metric(
            "Average study hours", f"{filtered_df['Hours_Studied'].mean():.2f}"
        )
    else:
        st.info("No students match the selected filters.")

    st.write(f"Filtered records: {len(filtered_df):,}")
    st.dataframe(filtered_df, use_container_width=True)
    st.download_button(
        "Download filtered records as CSV",
        data=filtered_df.to_csv(index=False).encode("utf-8"),
        file_name="filtered_student_records.csv",
        mime="text/csv",
    )

    st.subheader("Average exam score by parental involvement")
    parental_summary = (
        filtered_df.groupby("Parental_Involvement", as_index=False)["Exam_Score"]
        .mean()
        .rename(
            columns={
                "Parental_Involvement": "Parental Involvement",
                "Exam_Score": "Average Exam Score",
            }
        )
    )
    st.dataframe(parental_summary, use_container_width=True)

    st.subheader("Visualizations")
    if filtered_df.empty:
        st.warning("No students match the selected filters.")
    else:
        chart_columns = st.columns(2)

        gender_scores = filtered_df.groupby("Gender")["Exam_Score"].mean()
        gender_colors = {"Female": "#e07b91", "Male": "#4c78a8"}
        bar_colors = [
            gender_colors.get(gender, "steelblue") for gender in gender_scores.index
        ]
        figure, axis = plt.subplots(figsize=(4.5, 2.8))
        gender_scores.plot(kind="bar", ax=axis, color=bar_colors)
        axis.set_title("Average Exam Score by Gender")
        axis.set_xlabel("Gender")
        axis.set_ylabel("Average Exam Score")
        axis.tick_params(axis="x", rotation=0)
        for bar in axis.patches:
            score = bar.get_height()
            axis.annotate(
                f"{score:.2f}",
                (bar.get_x() + bar.get_width() / 2, score),
                ha="center",
                va="bottom",
                xytext=(0, 3),
                textcoords="offset points",
            )
        axis.margins(y=0.12)
        figure.tight_layout()
        chart_columns[0].pyplot(figure, use_container_width=False)
        plt.close(figure)

        performance_counts = filtered_df["Performance_Level"].value_counts()
        performance_colors = {
            "Excellent": "#59a14f",
            "Good": "#4c78a8",
            "Needs improvement": "#f2a541",
        }
        figure, axis = plt.subplots(figsize=(4.5, 2.8))
        wedges, _, _ = axis.pie(
            performance_counts,
            autopct=lambda percentage: (
                f"{percentage:.1f}%" if percentage >= 5 else ""
            ),
            startangle=90,
            colors=[performance_colors[level] for level in performance_counts.index],
            wedgeprops={"edgecolor": "white", "linewidth": 1},
        )
        axis.set_title("Performance Level Distribution")
        axis.legend(
            wedges,
            [
                f"{level} ({count:,})"
                for level, count in performance_counts.items()
            ],
            title="Performance level",
            loc="center left",
            bbox_to_anchor=(1.0, 0.5),
            frameon=False,
            fontsize=8,
            title_fontsize=9,
        )
        figure.subplots_adjust(right=0.68)
        chart_columns[1].pyplot(figure, use_container_width=False)
        plt.close(figure)

        figure, axis = plt.subplots(figsize=(4.5, 2.8))
        axis.hist(
            filtered_df["Exam_Score"],
            bins=15,
            color="cornflowerblue",
            edgecolor="black",
        )
        axis.set_title("Distribution of Exam Scores")
        axis.set_xlabel("Exam Score")
        axis.set_ylabel("Number of Students")
        figure.tight_layout()
        chart_columns[0].pyplot(figure, use_container_width=False)
        plt.close(figure)

        figure, axis = plt.subplots(figsize=(4.5, 2.8))
        axis.scatter(
            filtered_df["Hours_Studied"], filtered_df["Exam_Score"], alpha=0.6
        )
        axis.set_title("Study Hours vs Exam Scores")
        axis.set_xlabel("Hours Studied")
        axis.set_ylabel("Exam Score")
        figure.tight_layout()
        chart_columns[1].pyplot(figure, use_container_width=False)
        plt.close(figure)

with crud_section_tab:
    if "db_notice" in st.session_state:
        st.success(st.session_state.pop("db_notice"))
    st.subheader("Student Database")
    create_tab, browse_tab, update_tab, delete_tab = st.tabs(
        ["Add Student", "Browse and Search", "Update Student", "Delete Student"]
    )

    with create_tab:
        with st.form("create_student_form"):
            create_columns = st.columns(2)
            new_gender = create_columns[0].selectbox("Gender", ["Female", "Male"])
            new_age = create_columns[1].number_input(
                "Age", min_value=1, max_value=120, value=18, step=1
            )
            new_hours = create_columns[0].number_input(
                "Hours Studied", min_value=0, max_value=100, value=1, step=1
            )
            new_attendance = create_columns[1].number_input(
                "Attendance (%)", min_value=0, max_value=100, value=75, step=1
            )
            new_score = create_columns[0].number_input(
                "Exam Score", min_value=0, max_value=100, value=60, step=1
            )
            create_submitted = st.form_submit_button("Add Student")

        if create_submitted:
            new_values = {column: None for column in DATA_COLUMNS}
            new_values.update(
                {
                    "Gender": new_gender,
                    "Hours_Studied": new_hours,
                    "Attendance": new_attendance,
                    "Exam_Score": new_score,
                }
            )
            insert_student(new_age, new_values)
            st.session_state["db_notice"] = "Student record added."
            st.rerun()

    with browse_tab:
        database_records = read_students()
        st.dataframe(database_records, use_container_width=True, height=400)
        with st.form("search_student_form"):
            search_id = st.number_input(
                "Search by Student ID", min_value=1, value=1, step=1
            )
            search_submitted = st.form_submit_button("Search")
        if search_submitted:
            student_result = search_student(int(search_id))
            if student_result.empty:
                st.info("No student found with that ID.")
            else:
                st.dataframe(student_result, use_container_width=True)

    with update_tab:
        current_records = read_students()
        if current_records.empty:
            st.info("There are no student records to update.")
        else:
            student_ids = current_records["Student_ID"].tolist()
            selected_id = st.selectbox("Student ID to update", student_ids)
            selected_student = current_records.loc[
                current_records["Student_ID"] == selected_id
            ].iloc[0]
            with st.form("update_student_form"):
                update_columns = st.columns(2)
                current_gender = selected_student["Gender"]
                gender_options = ["Female", "Male"]
                if current_gender not in gender_options:
                    gender_options.append(current_gender)
                updated_gender = update_columns[0].selectbox(
                    "Gender",
                    gender_options,
                    index=gender_options.index(current_gender),
                )
                updated_age = update_columns[1].number_input(
                    "Age",
                    min_value=1,
                    max_value=120,
                    value=int(selected_student["Age"])
                    if pd.notna(selected_student["Age"])
                    else 18,
                    step=1,
                )
                updated_hours = update_columns[0].number_input(
                    "Hours Studied",
                    min_value=0,
                    max_value=100,
                    value=int(selected_student["Hours_Studied"]),
                    step=1,
                )
                updated_attendance = update_columns[1].number_input(
                    "Attendance (%)",
                    min_value=0,
                    max_value=100,
                    value=int(selected_student["Attendance"]),
                    step=1,
                )
                updated_score = update_columns[0].number_input(
                    "Exam Score",
                    min_value=0,
                    max_value=100,
                    value=int(selected_student["Exam_Score"]),
                    step=1,
                )
                update_submitted = st.form_submit_button("Update Student")

            if update_submitted:
                update_student(
                    int(selected_id),
                    updated_age,
                    updated_gender,
                    updated_hours,
                    updated_attendance,
                    updated_score,
                )
                st.session_state["db_notice"] = "Student record updated."
                st.rerun()

    with delete_tab:
        with st.form("delete_student_form"):
            delete_id = st.number_input(
                "Student ID to delete", min_value=1, value=1, step=1
            )
            confirm_delete = st.checkbox("Confirm deletion")
            delete_submitted = st.form_submit_button("Delete Student")
        if delete_submitted:
            if not confirm_delete:
                st.warning("Confirm deletion before removing a record.")
            else:
                deleted_count = delete_student(int(delete_id))
                st.session_state["db_notice"] = (
                    "Student record deleted."
                    if deleted_count
                    else "No student found with that ID."
                )
                st.rerun()