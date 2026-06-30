import streamlit as st
import google.generativeai as genai
import sqlite3
import pandas as pd
import datetime
import os
from io import BytesIO

# PAGE CONFIG

st.set_page_config(
    page_title="AI Productivity Suite",
    layout="wide"
)

# GEMINI CONFIGURATION

API_KEY = "API"

genai.configure(api_key=API_KEY)

model = genai.GenerativeModel("gemini-2.5-flash")

# DATABASE

conn = sqlite3.connect(
    "ai_productivity.db",
    check_same_thread=False
)

cursor = conn.cursor()

# CREATE TABLE

cursor.execute("""
CREATE TABLE IF NOT EXISTS history(

id INTEGER PRIMARY KEY AUTOINCREMENT,

module TEXT,

input_text TEXT,

output_text TEXT,

extra TEXT,

date TEXT

)
""")

conn.commit()

# SAVE HISTORY

def save_history(
    module,
    input_text,
    output_text,
    extra=""
):

    cursor.execute("""

    INSERT INTO history
    (
    module,
    input_text,
    output_text,
    extra,
    date
    )

    VALUES
    (?,?,?,?,?)

    """,

    (
        module,
        input_text,
        output_text,
        extra,
        datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )

    )

    conn.commit()

# LOAD HISTORY

def load_history():

    query = """
    SELECT *
    FROM history
    ORDER BY id DESC
    """

    return pd.read_sql(query, conn)

# DELETE RECORD

def delete_record(record_id):

    cursor.execute(
        "DELETE FROM history WHERE id=?",
        (record_id,)
    )

    conn.commit()

# DELETE ALL

def delete_all():

    cursor.execute("DELETE FROM history")

    conn.commit()

# SEARCH HISTORY

def search_history(keyword):

    query = """

    SELECT *

    FROM history

    WHERE

    module LIKE ?

    OR

    input_text LIKE ?

    OR

    output_text LIKE ?

    OR

    extra LIKE ?

    ORDER BY id DESC

    """

    key = f"%{keyword}%"

    return pd.read_sql(
        query,
        conn,
        params=(key, key, key, key)
    )

# EXPORT EXCEL

def export_excel(df):

    output = BytesIO()

    with pd.ExcelWriter(
        output,
        engine="openpyxl"
    ) as writer:

        df.to_excel(
            writer,
            index=False,
            sheet_name="History"
        )

    output.seek(0)

    return output

# GEMINI FUNCTION

def ask_gemini(prompt):

    try:

        response = model.generate_content(prompt)

        if response.text:

            return response.text

        return "No response generated."

    except Exception as e:

        return str(e)

# RESUME SCREENING

def analyze_resume(resume):

    prompt = f"""

You are an HR Recruiter.

Analyze the following resume.

Return:

Candidate Name

Skills

Experience

Strengths

Weaknesses

Recommendation
(Strong Hire / Consider / Reject)

Resume:

{resume}

"""

    return ask_gemini(prompt)

# MEETING NOTES

def generate_meeting_notes(text):

    prompt = f"""

Convert the following meeting transcript into professional notes.

Include:

Summary

Key Discussion

Action Items

Decisions

Transcript:

{text}

"""

    return ask_gemini(prompt)

# FEEDBACK ANALYSIS

def analyze_feedback(text):

    prompt = f"""

Analyze this customer feedback.

Return:

Sentiment

Category

Summary

Feedback:

{text}

"""

    return ask_gemini(prompt)

# EMAIL GENERATOR

def generate_email(subject, purpose):

    prompt = f"""

Write a professional email.

Subject:

{subject}

Purpose:

{purpose}

"""

    return ask_gemini(prompt)

# TEXT SUMMARIZER

def summarize_text(text):

    prompt = f"""

Summarize the following text.

Use bullet points.

Text:

{text}

"""

    return ask_gemini(prompt)

# DASHBOARD STATS

def get_dashboard_stats():

    df = load_history()

    total = len(df)

    if df.empty:
        return total, {}

    stats = df["module"].value_counts().to_dict()

    return total, stats

# SHOW DATAFRAME

def show_dataframe(df):

    st.dataframe(
        df,
        use_container_width=True,
        height=450
    )

# DOWNLOAD BUTTON

def download_dataframe(df):

    excel = export_excel(df)

    st.download_button(

        "📥 Download Excel",

        data=excel,

        file_name="AI_Productivity_History.xlsx",

        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    )

# SIDEBAR
if "page" not in st.session_state:
    st.session_state.page = "Dashboard"

st.sidebar.title("🤖 AI Productivity Suite")

if st.sidebar.button("🏠 Dashboard"):
    st.session_state.page = "Dashboard"

if st.sidebar.button("📄 Resume Screening"):
    st.session_state.page = "Resume Screening"

if st.sidebar.button("📝 Meeting Notes"):
    st.session_state.page = "Meeting Notes"

if st.sidebar.button("💬 Feedback Analyzer"):
    st.session_state.page = "Feedback Analyzer"

if st.sidebar.button("📧 Email Generator"):
    st.session_state.page = "Email Generator"

if st.sidebar.button("📚 Text Summarizer"):
    st.session_state.page = "Text Summarizer"

if st.sidebar.button("🗂 History"):
    st.session_state.page = "History"

choice = st.session_state.page

st.sidebar.title("AI Productivity Suite")
st.sidebar.markdown("---")

# DASHBOARD
if choice == "Dashboard":

    st.title("🤖 AI Productivity Suite Dashboard")

    total, stats = get_dashboard_stats()

    col1, col2 = st.columns(2)

    with col1:
        st.metric("📄 Resume Screening", stats.get("Resume Screening", 0))
        st.metric("💬 Feedback Analyzer", stats.get("Feedback Analyzer", 0))
        st.metric("📚 Text Summarizer", stats.get("Text Summarizer", 0))

    with col2:
        st.metric("📝 Meeting Notes", stats.get("Meeting Notes", 0))
        st.metric("📧 Email Generator", stats.get("Email Generator", 0))

    st.markdown("---")

    st.metric("📊 Total Records", total)

# RESUME SCREENING

elif choice == "Resume Screening":

    st.title("📄 Resume Screening")

    option = st.radio(

        "Input Method",

        [

            "Manual",

            "Excel Upload"

        ]

    )


    # Manual


    if option == "Manual":

        resume = st.text_area(

            "Paste Resume",

            height=300

        )

        if st.button("Analyze Resume"):

            if resume.strip() != "":

                result = analyze_resume(resume)

                st.success("Analysis Completed")

                st.write(result)

                save_history(

                    "Resume Screening",

                    resume,

                    result

                )

            else:

                st.warning("Enter a resume.")


    # Excel Upload


    else:

        file = st.file_uploader(

            "Upload Excel",

            type=["xlsx"]

        )

        if file is not None:

            df = pd.read_excel(file)

            st.dataframe(df)

            if st.button("Analyze All"):

                outputs = []

                for resume in df.iloc[:,0]:

                    result = analyze_resume(str(resume))

                    outputs.append(result)

                    save_history(

                        "Resume Screening",

                        str(resume),

                        result

                    )

                df["AI Analysis"] = outputs

                st.success("Completed")

                st.dataframe(df)

                download_dataframe(df)


# MEETING NOTES

elif choice == "Meeting Notes":

    st.title("📝 Meeting Notes Generator")

    transcript = st.text_area(

        "Meeting Transcript",

        height=300

    )

    if st.button("Generate Notes"):

        if transcript.strip() != "":

            notes = generate_meeting_notes(

                transcript

            )

            st.success("Generated")

            st.write(notes)

            save_history(

                "Meeting Notes",

                transcript,

                notes

            )

        else:

            st.warning("Enter transcript.")


# FEEDBACK ANALYZER

elif choice == "Feedback Analyzer":

    st.title("💬 Feedback Analyzer")

    mode = st.radio(

        "Choose",

        [

            "Manual",

            "Excel Upload"

        ]

    )


    # Manual


    if mode == "Manual":

        feedback = st.text_area(

            "Customer Feedback",

            height=250

        )

        if st.button("Analyze Feedback"):

            if feedback.strip() != "":

                result = analyze_feedback(

                    feedback

                )

                st.success("Completed")

                st.write(result)

                save_history(

                    "Feedback Analyzer",

                    feedback,

                    result

                )

            else:

                st.warning("Enter feedback.")



    # Excel Upload

    else:

        file = st.file_uploader(

            "Upload Feedback Excel",

            type=["xlsx"]

        )

        if file is not None:

            df = pd.read_excel(file)

            st.dataframe(df)

            if st.button("Analyze Feedback File"):

                outputs = []

                for feedback in df.iloc[:,0]:

                    result = analyze_feedback(

                        str(feedback)

                    )

                    outputs.append(result)

                    save_history(

                        "Feedback Analyzer",

                        str(feedback),

                        result

                    )

                df["AI Analysis"] = outputs

                st.success("Completed")

                st.dataframe(df)

                download_dataframe(df)


# EMAIL GENERATOR

elif choice == "Email Generator":

    st.title("📧 AI Email Generator")

    subject = st.text_input("Email Subject")

    purpose = st.text_area(
        "Purpose / Instructions",
        height=250
    )

    if st.button("Generate Email"):

        if subject.strip() != "" and purpose.strip() != "":

            email = generate_email(
                subject,
                purpose
            )

            st.success("Email Generated")

            st.write(email)

            save_history(
                "Email Generator",
                purpose,
                email,
                subject
            )

        else:

            st.warning("Please enter both Subject and Purpose.")


# TEXT SUMMARIZER


elif choice == "Text Summarizer":

    st.title("📚 AI Text Summarizer")

    text = st.text_area(
        "Enter Text",
        height=300
    )

    if st.button("Summarize"):

        if text.strip() != "":

            summary = summarize_text(text)

            st.success("Summary Generated")

            st.write(summary)

            save_history(
                "Text Summarizer",
                text,
                summary
            )

        else:

            st.warning("Please enter text.")

# HISTORY

elif choice == "History":

    st.title("📜 AI History")

    df = load_history()

    if df.empty:

        st.info("No records available.")

    else:

        search = st.text_input("Search")

        if search:

            df = search_history(search)

        st.dataframe(
            df,
            use_container_width=True,
            height=500
        )

        st.markdown("---")

        col1, col2, col3 = st.columns(3)

        with col1:

            download_dataframe(df)

        with col2:

            delete_id = st.number_input(
                "Record ID",
                min_value=1,
                step=1
            )

            if st.button("Delete Record"):

                delete_record(delete_id)

                st.success("Record Deleted")

                st.rerun()

        with col3:

            if st.button("Delete All"):

                delete_all()

                st.success("All Records Deleted")

                st.rerun()

