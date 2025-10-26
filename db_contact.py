import streamlit as st
import pandas as pd
import time
import mysql.connector

# ------------------- CONTACT MODULE -------------------
def run_contact(current_user_id, current_username, get_connection_func):
    # ------------------- CUSTOM CSS -------------------
    st.markdown("""
    <style>
    .main .block-container {
        max-width: 100% !important;
        padding-left: 5% !important;
        padding-right: 5% !important;
        padding-top: 2rem !important;
    }
    .stApp {
        max-width: 100% !important;
    }
    .stDataFrame {
        width: 100% !important;
    }
    .row-widget.stColumns {
        width: 100% !important;
    }
    .stForm {
        width: 100% !important;
    }
    .section-header {
        font-size: 1.8rem;
        font-weight: bold;
        margin-bottom: 1.5rem;
        color: #1f77b4;
        border-bottom: 2px solid #1f77b4;
        padding-bottom: 0.5rem;
    }
    .stTextInput input, .stSelectbox select, textarea {
        width: 100% !important;
    }
    </style>
    """, unsafe_allow_html=True)

    # ------------------- HEADER -------------------
    st.markdown('<div class="section-header">👤 CONTACT MANAGEMENT SYSTEM</div>', unsafe_allow_html=True)
    tab1, tab2 = st.tabs(["🔍 Search & Edit Contacts", "➕ Add New Contact"])

    # ------------------- DB FUNCTIONS -------------------
    def upsert_contact(id, **data):
        try:
            conn = get_connection_func()
            cursor = conn.cursor()
            if id:
                query = """
                    UPDATE Contact SET
                        AccountId=%s, Salutation=%s, FirstName=%s, LastName=%s,
                        Title=%s, Department=%s, Birthdate=%s, Phone=%s,
                        MobilePhone=%s, Email=%s, MailingCity=%s, MailingCountry=%s,
                        Description=%s
                    WHERE id=%s
                """
                cursor.execute(query, (
                    data["AccountId"], data["Salutation"], data["FirstName"], data["LastName"],
                    data["Title"], data["Department"], data["Birthdate"], data["Phone"],
                    data["MobilePhone"], data["Email"], data["MailingCity"], data["MailingCountry"],
                    data["Description"], id
                ))
            else:
                query = """
                    INSERT INTO Contact
                    (AccountId, Salutation, FirstName, LastName, Title, Department, Birthdate,
                     Phone, MobilePhone, Email, MailingCity, MailingCountry, Description, Owner_Id, mis_deleted)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,0)
                """
                cursor.execute(query, (
                    data["AccountId"], data["Salutation"], data["FirstName"], data["LastName"],
                    data["Title"], data["Department"], data["Birthdate"], data["Phone"],
                    data["MobilePhone"], data["Email"], data["MailingCity"], data["MailingCountry"],
                    data["Description"], current_user_id
                ))
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except Exception as e:
            st.error(f"❌ DB Error: {e}")
            return False

    def mark_contact_for_deletion(id):
        try:
            conn = get_connection_func()
            cursor = conn.cursor()
            cursor.execute("UPDATE Contact SET mis_deleted = 1 WHERE id=%s", (id,))
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except Exception as e:
            st.error(f"❌ DB Error: {e}")
            return False

    def search_contacts(name_search):
        try:
            conn = get_connection_func()
            cursor = conn.cursor(dictionary=True)

            if current_username.lower() == "admin":
                query = """
                    SELECT c.*, a.Name AS account_name, u.username AS owner_name
                    FROM Contact c
                    LEFT JOIN Account a ON c.AccountId = a.id
                    LEFT JOIN users u ON c.Owner_Id = u.id
                    WHERE (c.FirstName LIKE %s OR c.LastName LIKE %s)
                    AND (c.mis_deleted IS NULL OR c.mis_deleted = 0)
                """
                cursor.execute(query, (f"%{name_search}%", f"%{name_search}%"))
            else:
                query = """
                    SELECT c.*, a.Name AS account_name, u.username AS owner_name
                    FROM Contact c
                    LEFT JOIN Account a ON c.AccountId = a.id
                    LEFT JOIN users u ON c.Owner_Id = u.id
                    WHERE (c.FirstName LIKE %s OR c.LastName LIKE %s)
                    AND c.Owner_Id=%s
                    AND (c.mis_deleted IS NULL OR c.mis_deleted = 0)
                """
                cursor.execute(query, (f"%{name_search}%", f"%{name_search}%", current_user_id))

            results = cursor.fetchall()
            cursor.close()
            conn.close()
            return results
        except Exception as e:
            st.error(f"❌ DB Error: {e}")
            return []

    def get_accounts_list():
        try:
            conn = get_connection_func()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT id, Name FROM Account WHERE mis_deleted = 0 ORDER BY Name")
            rows = cursor.fetchall()
            cursor.close()
            conn.close()
            return rows
        except Exception as e:
            st.error(f"❌ Could not fetch accounts: {e}")
            return []

    # ------------------- FORM BUILDER -------------------
    def build_contact_fields(prefix="new", contact=None):
        if contact is None:
            contact = {}

        accounts = get_accounts_list()
        account_options = {a["Name"]: a["id"] for a in accounts}
        selected_account = contact.get("AccountId")
        account_name = next((k for k, v in account_options.items() if v == selected_account), "")

        col1, col2, col3 = st.columns(3)
        with col1:
            Salutation = st.selectbox("Salutation", ["", "Mr.", "Mrs.", "Ms.", "Dr."],
                                      index=0 if not contact.get("Salutation") else ["", "Mr.", "Mrs.", "Ms.", "Dr."].index(contact["Salutation"]),
                                      key=f"sal_{prefix}")
            FirstName = st.text_input("First Name *", value=contact.get("FirstName", ""), key=f"fname_{prefix}")
            LastName = st.text_input("Last Name *", value=contact.get("LastName", ""), key=f"lname_{prefix}")
            Title = st.text_input("Title", value=contact.get("Title", ""), key=f"title_{prefix}")

        with col2:
            Department = st.text_input("Department", value=contact.get("Department", ""), key=f"dept_{prefix}")
            Birthdate = st.date_input("Birthdate", value=contact.get("Birthdate", None) if contact.get("Birthdate") else None, key=f"bdate_{prefix}")
            Phone = st.text_input("Phone", value=contact.get("Phone", ""), key=f"phone_{prefix}")
            MobilePhone = st.text_input("Mobile", value=contact.get("MobilePhone", ""), key=f"mobile_{prefix}")

        with col3:
            Email = st.text_input("Email", value=contact.get("Email", ""), key=f"email_{prefix}")
            MailingCity = st.text_input("City", value=contact.get("MailingCity", ""), key=f"city_{prefix}")
            MailingCountry = st.text_input("Country", value=contact.get("MailingCountry", ""), key=f"country_{prefix}")
            AccountId = st.selectbox("Linked Account", [""] + list(account_options.keys()),
                                     index=(list(account_options.keys()).index(account_name) + 1) if account_name in account_options else 0,
                                     key=f"acct_{prefix}")

        Description = st.text_area("Description", value=contact.get("Description", ""), key=f"desc_{prefix}")

        return {
            "Salutation": Salutation,
            "FirstName": FirstName,
            "LastName": LastName,
            "Title": Title,
            "Department": Department,
            "Birthdate": Birthdate,
            "Phone": Phone,
            "MobilePhone": MobilePhone,
            "Email": Email,
            "MailingCity": MailingCity,
            "MailingCountry": MailingCountry,
            "Description": Description,
            "AccountId": account_options.get(AccountId, None)
        }

    # ------------------- TAB 1: SEARCH & EDIT -------------------
    with tab1:
        st.markdown("### Search Existing Contacts")
        search_col1, search_col2 = st.columns([4, 1])
        with search_col1:
            search_name = st.text_input("Enter contact name to search", placeholder="Type name here...", key="search_input")
        with search_col2:
            st.write("")
            search_clicked = st.button("🔍 Search", key="search_btn")

        if search_name or search_clicked:
            results = search_contacts(search_name)
            if results:
                st.success(f"✅ Found {len(results)} contact(s).")
                display_data = [{
                    "Full Name": f"{r['FirstName']} {r['LastName']}",
                    "Email": r["Email"],
                    "Phone": r["Phone"],
                    "Account": r.get("account_name", ""),
                    "Owner": r.get("owner_name", "")
                } for r in results]

                df = pd.DataFrame(display_data)
                st.markdown("### 📊 Search Results")
                st.dataframe(df, width="stretch", height=300)  # ✅ Modernized

                options = [f"{r['FirstName']} {r['LastName']} | {r['Email']} | {r.get('account_name','')}" for r in results]
                selected_idx = st.selectbox("Select record to edit/delete", range(len(results)), format_func=lambda x: options[x])
                record = results[selected_idx]

                st.markdown("### ✏️ Edit Selected Contact")
                with st.form(f"edit_form_{record['id']}"):
                    updated_data = build_contact_fields(prefix=f"edit_{record['id']}", contact=record)
                    btn_col1, btn_col2, btn_col3 = st.columns([1, 1, 2])
                    with btn_col1:
                        submitted = st.form_submit_button("💾 Update Record", type="primary")
                    with btn_col2:
                        delete_clicked = st.form_submit_button("🗑️ Mark for Deletion")

                    if submitted:
                        success = upsert_contact(record["id"], **updated_data)
                        if success:
                            st.success("✅ Contact updated successfully!")
                            time.sleep(1)
                            st.rerun()

                    if delete_clicked:
                        marked = mark_contact_for_deletion(record["id"])
                        if marked:
                            st.warning("⚠️ Contact marked for deletion.")
                            time.sleep(1)
                            st.rerun()
            else:
                st.warning("🔍 No contacts found.")

    # ------------------- TAB 2: ADD NEW CONTACT -------------------
    with tab2:
        st.markdown("### Create New Contact")
        with st.form("new_contact_form", clear_on_submit=True):
            new_contact = build_contact_fields(prefix="new")
            submit_col1, submit_col2, submit_col3 = st.columns([2, 1, 2])
            with submit_col2:
                submitted_new = st.form_submit_button("💾 Save New Contact", type="primary")

            if submitted_new:
                if new_contact["FirstName"] and new_contact["LastName"]:
                    success = upsert_contact(None, **new_contact)
                    if success:
                        st.success("✅ New contact successfully saved to database!")
                        time.sleep(1)
                        st.rerun()
                else:
                    st.error("❌ Please fill all required fields (First Name, Last Name).")
