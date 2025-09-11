import streamlit as st
import pandas as pd
import plotly.express as px
import json
import os

st.set_page_config(page_title="Simple Finance App", page_icon="💰", layout="wide")

category_file = "categories.json"

if "categories" not in st.session_state:
    st.session_state.categories = {
        "Uncategorized": [],
    }
    
if os.path.exists(category_file):
    with open(category_file, "r") as f:
        st.session_state.categories = json.load(f)
        
def save_categories():
    with open(category_file, "w") as f:
        json.dump(st.session_state.categories, f)

def suggest_category(details):
    # Simple keyword-based rules
    rules = {
        'AMAZON': 'Shopping',
        'NOON': 'Shopping',
        'LULU': 'Groceries',
        'SPINNEYS': 'Groceries',
        'UBER': 'Transport',
        'NETFLIX': 'Entertainment',
        'APPLE': 'Shopping',
        'HILTON': 'Travel',
        'BOOKING': 'Travel',
        'ZOMATO': 'Food',
        'EMIRATES INSURANCE': 'Insurance',
        'ADCB BANK FEE': 'Bank Fees',
        'ETIHAD AIRWAYS': 'Travel',
        'CARD PAYMENT': 'Payments',
    }
    details_upper = details.upper()
    for keyword, category in rules.items():
        if keyword in details_upper:
            return category
    return None

def categorize_transactions(df):
    # Use rules to auto-categorize all transactions
    rules = {
        'AMAZON': 'Shopping',
        'NOON': 'Shopping',
        'LULU': 'Groceries',
        'SPINNEYS': 'Groceries',
        'UBER': 'Transport',
        'NETFLIX': 'Entertainment',
        'APPLE': 'Shopping',
        'HILTON': 'Travel',
        'BOOKING': 'Travel',
        'ZOMATO': 'Food',
        'EMIRATES INSURANCE': 'Insurance',
        'ADCB BANK FEE': 'Bank Fees',
        'ETIHAD AIRWAYS': 'Travel',
        'CARD PAYMENT': 'Payments',
        'INSURANCE': 'Insurance',
        'FEE': 'Bank Fees',
        'AIRWAYS': 'Travel',
        'PAYMENT': 'Payments',
        'COM': 'Shopping',
        'AE': 'Shopping',
        'DUBAI': 'Travel',
        'SETTLED': 'Other',
        'REVERSED': 'Other',
    }
    def get_category(details):
        if not isinstance(details, str) or not details.strip():
            return 'Other'
        details_upper = details.upper()
        for keyword, category in rules.items():
            if keyword in details_upper:
                return category
        return 'Other'
    df['Category'] = df['Details'].apply(get_category)
    df['Category'] = df['Category'].fillna('Other')
    return df  

def load_transactions(file):
    try:
        df = pd.read_csv(file)
        df.columns = [col.strip() for col in df.columns]
        df["Amount"] = df["Amount"].str.replace(",", "").astype(float)
        df["Date"] = pd.to_datetime(df["Date"], format="%d %b %Y")
        return categorize_transactions(df)
    except Exception as e:
        st.error(f"Error processing file: {str(e)}")
        return None



def add_keyword_to_category(category, keyword):
    keyword = keyword.strip()
    if keyword and keyword not in st.session_state.categories[category]:
        st.session_state.categories[category].append(keyword)
        save_categories()
        return True
    
    return False

def main():
    st.title("Simple Finance Dashboard")
    
    uploaded_file = st.file_uploader("Upload your transaction CSV file", type=["csv"])

    if uploaded_file is not None:
        df = load_transactions(uploaded_file)
        if df is not None:
            debits_df = df[df["Debit/Credit"] == "Debit"].copy()
            credits_df = df[df["Debit/Credit"] == "Credit"].copy()
            st.session_state.debits_df = debits_df.copy()
            tab1, tab2, tab3 = st.tabs(["Expenses (Debits)", "Payments (Credits)", "Monthly Summary & Patterns"])
            with tab1:
                new_category = st.text_input("New Category Name")
                add_button = st.button("Add Category")
                if add_button and new_category:
                    if new_category not in st.session_state.categories:
                        st.session_state.categories[new_category] = []
                        save_categories()
                        st.rerun()

                st.subheader("Your Expenses")
                # Show suggested category if available
                show_df = st.session_state.debits_df[["Date", "Details", "Amount", "Category"]].copy()
                if "Suggested Category" in st.session_state.debits_df.columns:
                    show_df["Suggested Category"] = st.session_state.debits_df["Suggested Category"]
                edited_df = st.data_editor(
                    show_df,
                    column_config={
                        "Date": st.column_config.DateColumn("Date", format="DD/MM/YYYY"),
                        "Amount": st.column_config.NumberColumn("Amount", format="%.2f AED"),
                        "Category": st.column_config.SelectboxColumn(
                            "Category",
                            options=list(st.session_state.categories.keys())
                        ),
                        "Suggested Category": st.column_config.TextColumn("Suggested Category", disabled=True)
                    },
                    hide_index=True,
                    use_container_width=True,
                    key="category_editor"
                )

                save_button = st.button("Apply Changes", type="primary")
                if save_button:
                    for idx, row in edited_df.iterrows():
                        new_category = row["Category"]
                        if new_category == st.session_state.debits_df.at[idx, "Category"]:
                            continue
                        details = row["Details"]
                        st.session_state.debits_df.at[idx, "Category"] = new_category
                        add_keyword_to_category(new_category, details)

                st.subheader('Expense Summary')
                category_totals = st.session_state.debits_df.groupby("Category")["Amount"].sum().reset_index()
                category_totals = category_totals.sort_values("Amount", ascending=False)

                st.dataframe(
                    category_totals, 
                    column_config={
                     "Amount": st.column_config.NumberColumn("Amount", format="%.2f AED")   
                    },
                    use_container_width=True,
                    hide_index=True
                )

                fig = px.pie(
                    category_totals,
                    values="Amount",
                    names="Category",
                    title="Expenses by Category"
                )
                st.plotly_chart(fig, use_container_width=True)
                
            with tab2:
                st.subheader("Payments Summary")
                total_payments = credits_df["Amount"].sum()
                st.metric("Total Payments", f"{total_payments:,.2f} AED")
                st.write(credits_df)

            with tab3:
                st.subheader("Monthly Expense Summary")
                # Add a 'Month' column for grouping
                debits_df["Month"] = debits_df["Date"].dt.to_period("M").astype(str)
                monthly_summary = debits_df.groupby("Month")["Amount"].sum().reset_index()
                monthly_summary = monthly_summary.sort_values("Month")
                st.dataframe(
                    monthly_summary,
                    column_config={
                        "Amount": st.column_config.NumberColumn("Amount", format="%.2f AED")
                    },
                    use_container_width=True,
                    hide_index=True
                )
                st.subheader("Spending Patterns Over Time")
                fig2 = px.line(
                    monthly_summary,
                    x="Month",
                    y="Amount",
                    markers=True,
                    title="Monthly Spending Pattern"
                )
                fig2.update_traces(line_color="#FF5733")
                st.plotly_chart(fig2, use_container_width=True)

if __name__ == "__main__":
    main()
