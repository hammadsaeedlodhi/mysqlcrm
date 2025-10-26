import streamlit as st
import mysql.connector
import pandas as pd
import time
import db_account
import db_contact
import db_opportunity


# Set page config for wide layout
st.set_page_config(
    page_title="CRM System",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ------------------- DATABASE CONFIG -------------------
def get_connection():
    """Single connection for all database operations"""
    return mysql.connector.connect(
        host="myhsldb.cjsysowmeja2.us-east-2.rds.amazonaws.com",
        user="admin",
        password="Mmahin2006",
        database="myhsldb"
    )

def verify_user(username, password):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE username=%s AND password=%s", (username, password))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    return user

# Initialize session state
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "user" not in st.session_state:
    st.session_state.user = None
if "user_id" not in st.session_state:
    st.session_state.user_id = None
if "username" not in st.session_state:
    st.session_state.username = None

# ------------------- LOGIN SCREEN -------------------

if not st.session_state.authenticated:
    st.title("🔐 MySQL Login Page")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        user = verify_user(username, password)
        if user:
            st.session_state.authenticated = True
            st.session_state.user = user["username"]
            st.session_state.user_id = user["id"]
            st.session_state.username = user["username"]
            st.success(f"✅ Welcome {user['username']}! Access granted.")
            time.sleep(2)
            st.rerun()
        else:
            st.error("❌ Invalid username or password.")

# ------------------- MAIN CRUD APP (after login) -------------------

if st.session_state.authenticated:
    st.title(f"🏦 Welcome {st.session_state.user}!")
    st.write("Select the object you want to work on:")

    choice = st.selectbox("Select Object:",
        ["--Select Option--", "Account", "Contact", "Opportunity"]
    )
    st.session_state.current_object = choice
    st.write("---")

    if choice == "Account":
        db_account.run_account(st.session_state.user_id, st.session_state.username, get_connection)
    elif choice == "Contact":
       db_contact.run_contact(st.session_state.user_id, st.session_state.username, get_connection)
    elif choice == "Opportunity":
      db_opportunity.run_opportunity(st.session_state.user_id, st.session_state.username, get_connection)