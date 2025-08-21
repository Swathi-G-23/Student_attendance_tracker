import streamlit as st
import sqlite3
import pandas as pd
from datetime import date

# ---------- DATABASE SETUP ----------
def init_db():
    conn = sqlite3.connect("attendance.db")
    c = conn.cursor()
    # Students Table
    c.execute("""CREATE TABLE IF NOT EXISTS students (
                 id INTEGER PRIMARY KEY,
                 name TEXT NOT NULL)""")
    # Attendance Table
    c.execute("""CREATE TABLE IF NOT EXISTS attendance (
                 student_id INTEGER,
                 att_date TEXT,
                 status TEXT,
                 FOREIGN KEY(student_id) REFERENCES students(id))""")
    conn.commit()
    conn.close()

def add_student(student_id, name):
    conn = sqlite3.connect("attendance.db")
    c = conn.cursor()
    try:
        c.execute("INSERT INTO students (id, name) VALUES (?, ?)", (student_id, name))
        conn.commit()
    except sqlite3.IntegrityError:
        st.warning("⚠️ Student ID already exists.")
    conn.close()

def get_students():
    conn = sqlite3.connect("attendance.db")
    df = pd.read_sql("SELECT * FROM students", conn)
    conn.close()
    return df

def mark_attendance(student_id, status):
    conn = sqlite3.connect("attendance.db")
    c = conn.cursor()
    today = str(date.today())
    c.execute("INSERT INTO attendance (student_id, att_date, status) VALUES (?, ?, ?)", 
              (student_id, today, status))
    conn.commit()
    conn.close()

def get_attendance():
    conn = sqlite3.connect("attendance.db")
    df = pd.read_sql("""SELECT s.id, s.name, a.att_date, a.status 
                        FROM students s 
                        LEFT JOIN attendance a ON s.id = a.student_id""", conn)
    conn.close()
    return df

def attendance_percentage():
    df = get_attendance()
    if df.empty:
        return pd.DataFrame()
    total_days = df.groupby("id")["att_date"].nunique()
    present_days = df[df["status"]=="Present"].groupby("id")["att_date"].nunique()
    percentage = (present_days / total_days * 100).fillna(0).round(2)
    students = get_students().set_index("id")
    result = pd.DataFrame({
        "Name": students["name"],
        "Attendance %": percentage
    }).fillna(0).reset_index()
    return result


# ---------- STREAMLIT UI ----------
def main():
    st.title("🎓 Student Attendance Tracker")

    menu = ["Add Student", "Mark Attendance", "View Report", "Attendance %"]
    choice = st.sidebar.selectbox("Menu", menu)

    if choice == "Add Student":
        st.subheader("➕ Add New Student")
        id_ = st.number_input("Enter Student ID", min_value=1, step=1)
        name = st.text_input("Enter Student Name")
        if st.button("Add"):
            add_student(id_, name)
            st.success(f"Student {name} added successfully ✅")

    elif choice == "Mark Attendance":
        st.subheader("📝 Mark Attendance")
        students = get_students()
        if students.empty:
            st.warning("No students found. Please add students first.")
        else:
            for _, row in students.iterrows():
                status = st.radio(f"{row['id']} - {row['name']}", ["Present", "Absent"], key=row['id'])
                if st.button(f"Save {row['name']}", key="btn"+str(row['id'])):
                    mark_attendance(row['id'], status)
                    st.success(f"Attendance saved for {row['name']}")

    elif choice == "View Report":
        st.subheader("📊 Attendance Report")
        df = get_attendance()
        if df.empty:
            st.info("No attendance records yet.")
        else:
            st.dataframe(df)

    elif choice == "Attendance %":
        st.subheader("📈 Attendance Percentage")
        df = attendance_percentage()
        if df.empty:
            st.info("No records to calculate.")
        else:
            st.dataframe(df)


if __name__ == "__main__":
    init_db()
    main()
