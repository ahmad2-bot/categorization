import streamlit as st
import pandas as pd
import os
import shutil
import zipfile
from io import BytesIO
from rapidfuzz import fuzz

# Define category keywords
CATEGORIES = {
    "Roofing": ["roof", "shingles", "re-roof","roofing"],
    "Drywall": ["drywall", "sheetrock", "gypsum","drywall"],
    "Flooring": ["flooring", "vinyl", "hardwood"],
    "Framing": ["framing", "studs", "carpentry","flooring"],
    "HVAC": ["hvac", "duct", "cooling"],
    "Electrical": ["electrical", "wiring", "panel"],
    "Plumbing": ["plumbing", "drain", "sewer"],
    "General Contractor": ["gc", "general contractor", "construction"],
    "Masonry": ["masonry", "brick", "block"],
}

IGNORED_PHRASES = {"animal proofing", "wildlife control", "site inspection"}


def detect_category(text):
    text = str(text).lower()
    if any(phrase in text for phrase in IGNORED_PHRASES):
        return None
    for category, keywords in CATEGORIES.items():
        for keyword in keywords:
            if fuzz.partial_ratio(keyword.lower(), text) > 80:
                return category
    return "Others"


def clean_and_categorize(df, cat_columns):
    df = df.copy()
    df['Category'] = 'Others'
    for index, row in df.iterrows():
        combined_text = " ".join([str(row[col]) for col in cat_columns if pd.notna(row[col])])
        cat = detect_category(combined_text)
        if cat:
            df.at[index, 'Category'] = cat
    return df


def remove_duplicates(df, email_column):
    return df.drop_duplicates(subset=email_column, keep='first')


def combine_names(df, first_name_col=None, last_name_col=None):
    if first_name_col and last_name_col:
        df['Full Name'] = df[first_name_col].fillna('') + ' ' + df[last_name_col].fillna('')
    return df


def save_category_files(df, output_columns):
    zip_buffer = BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zipf:
        for category in df['Category'].unique():
            category_df = df[df['Category'] == category][output_columns + ['Category']]
            file_name = f"{category}.xlsx"
            xlsx_io = BytesIO()
            category_df.to_excel(xlsx_io, index=False)
            zipf.writestr(file_name, xlsx_io.getvalue())
    zip_buffer.seek(0)
    return zip_buffer


# Streamlit UI
st.title("Construction Estimation Categorizer")

uploaded_file = st.file_uploader("Upload your Excel file", type=["xlsx"])

if uploaded_file:
    df = pd.read_excel(uploaded_file)
    st.write("Sample of uploaded data:")
    st.dataframe(df.head())
    st.subheader("Name Columns Configuration")

    combine_names_option = st.checkbox("Do you want to combine First and Last Name columns?")

    first_name_col = None
    last_name_col = None

    if combine_names_option:
        first_name_col = st.selectbox("Select First Name column", df.columns)
        last_name_col = st.selectbox("Select Last Name column", df.columns)
        df = combine_names(df, first_name_col, last_name_col)


    cat_columns = st.multiselect("Select column(s) for categorization decision", options=df.columns)
    output_columns = st.multiselect("Select columns to include in output", options=df.columns)

    if st.button("Process and Categorize"):
        if not cat_columns or not output_columns:
            st.warning("Please select columns for both categorization and output.")
        else:
            with st.spinner("Processing..."):
                df = combine_names(df)
                df = clean_and_categorize(df, cat_columns)
                df = remove_duplicates(df, email_column='Email' if 'Email' in df.columns else output_columns[0])
                zip_file = save_category_files(df, output_columns + (['Full Name'] if 'Full Name' in df.columns else []))

            st.success("Categorization complete. Download your ZIP file below:")
            st.download_button("Download Categorized Files", zip_file, file_name="categorized_data.zip", mime="application/zip")
