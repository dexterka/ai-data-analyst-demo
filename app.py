# import modules
# core
import os
import re
from dotenv import load_dotenv
# data handling
import pandas as pd
import pandasql as ps
# LLM
from openai import OpenAI
# visuals
import streamlit as st

# load environment variables from .env file
load_dotenv()

# read OpenAI API key from environment variable
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# clean column names in data
def clean_column_name(name):
    # lowercase
    name = name.lower()
    # replace unwanted characters with underscore
    name = re.sub(r"[ .\-/\\]+", "_", name)
    # remove any characters that are NOT alphanumeric or underscore
    name = re.sub(r"[^a-z0-9_]", "", name)
    # remove leading numbers or underscores until a letter (optional)
    name = re.sub(r"^[^a-z]+", "", name)
    if not name:
        name = "col"
    return name

# cache data loading from Excel
@st.cache_data
def load_data(file_path):
    df = pd.read_excel(file_path)
    new_cols = [clean_column_name(col) for col in df.columns]
    df.columns = new_cols
    return df

# generate SQL query from natural language question with column validation
def question_to_sql(question, table_name, column_names):
    system_prompt = (
    f"You are a helpful assistant that converts natural language questions into SQL queries. "
    f"The data is stored in a table called '{table_name}' with the following columns: {', '.join(column_names)}. "
    f"Your task is to return only the SQL query that answers the question, with no explanations, comments or markdown syntax. "
    f"Make sure to explicitly use and present the column names in your query. "
    f"The query should return meaningful and reasonable results."
)
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question}
        ],
        max_tokens=150,
        temperature=0,
    )
    sql_query = response.choices[0].message.content.strip()
    
    # clean response
    sql_query = sql_query.strip("` ").strip()
    
    return sql_query

# run SQL query
def run_sql_query(df, query):
    try:
        result_df = ps.sqldf(query, locals())
        return result_df
    except Exception as e:
        return f"❌ Error running SQL query: {e}"

# Streamlit main function
def main():
    st.title("🤖 AI Data analyst demo")

    uploaded_file = st.file_uploader("📂 Upload Excel file", type=["xlsx"])
    if uploaded_file:
        df = load_data(uploaded_file)
        st.write("🗂️ **Sample data preview:**")
        st.dataframe(df.head())

        column_names = df.columns.tolist()

        question = st.text_input("❓ Ask a data question (e.g. How many rows have empty values in column X?)",
                                 placeholder="Type your question here and press Get answer button to apply"
        )

        if st.button("🚀 Get answer") and question:
            with st.spinner("⏳ Processing your question..."):
                # generate SQL from question using new OpenAI API
                sql_query = question_to_sql(question, "df", column_names)
                st.write("📝 **Generated SQL query:**")
                st.code(sql_query)

                # run SQL on Polars DataFrame
                result = run_sql_query(df, sql_query)

                st.write("📊 **Query result:**")
                if isinstance(result, pd.DataFrame):
                    st.dataframe(result)
                else:
                    st.error(result)

if __name__ == "__main__":
    main()