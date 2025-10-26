import streamlit as st
import pandas as pd
import time
import mysql.connector

# ------------------- ACCOUNT MODULE -------------------
def run_account(current_user_id, current_username, get_connection_func):
    
    # ------------------- PAGE STYLE -------------------
    st.markdown("""
    <style>
    .main .block-container {
        max-width: 100% !important;
        padding-left: 5% !important;
        padding-right: 5% !important;
        padding-top: 2rem !important;
    }
    .stApp, .stDataFrame, .row-widget.stColumns, .stForm {
        width: 100% !important;
    }
    .css-1d391kg { max-width: 100% !important; }
    .section-header {
        font-size: 1.8rem;
        font-weight: bold;
        margin-bottom: 1.5rem;
        color: #1f77b4;
        border-bottom: 2px solid #1f77b4;
        padding-bottom: 0.5rem;
    }
    .stTextInput input, .stSelectbox select {
        width: 100% !important;
    }
    </style>
    """, unsafe_allow_html=True)
    
    st.markdown('<div class="section-header">🏦 ACCOUNT MANAGEMENT SYSTEM</div>', unsafe_allow_html=True)
    
    # ------------------- TABS -------------------
    tab1, tab2, tab3 = st.tabs(["🔍 Search & Edit Accounts", "➕ Add New Account", "📦 Bulk Upload Records"])
    
    # ------------------- CRUD FUNCTIONS -------------------

    def upsert_account(id, name, phone, industry, rating, country, active, account_type):
        try:
            conn = get_connection_func()
            cursor = conn.cursor()
            if id:
                query = """
                    UPDATE Account SET
                    Name=%s, Phone=%s, Industry=%s, Rating=%s, Country=%s, Active=%s, mis_synced=%s, AccountType=%s
                    WHERE id=%s
                """
                cursor.execute(query, (name, phone, industry, rating, country, active, 0, account_type, id))
            else:
                query = """
                    INSERT INTO Account
                    (Name, Phone, Industry, Rating, Country, Active, AccountType, Owner_Id, mis_deleted, mis_synced)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 0, 0)
                """
                cursor.execute(query, (name, phone, industry, rating, country, active, account_type, current_user_id))
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except Exception as e:
            st.error(f"❌ DB Error: {e}")
            return False

    def mark_account_for_deletion(id):
        try:
            conn = get_connection_func()
            cursor = conn.cursor()
            cursor.execute("UPDATE Account SET mis_deleted = 1 WHERE id=%s", (id,))
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except Exception as e:
            st.error(f"❌ DB Error: {e}")
            return False

    def search_accounts(name_search):
        try:
            conn = get_connection_func()
            cursor = conn.cursor(dictionary=True)
            
            if current_username.lower() == "admin":
                query = """
                    SELECT a.*, u.username as owner_name 
                    FROM Account a 
                    LEFT JOIN users u ON a.Owner_Id = u.id 
                    WHERE a.Name LIKE %s AND (a.mis_deleted IS NULL OR a.mis_deleted = 0)
                """
                cursor.execute(query, (f"%{name_search}%",))
            else:
                query = """
                    SELECT a.*, u.username as owner_name 
                    FROM Account a 
                    LEFT JOIN users u ON a.Owner_Id = u.id 
                    WHERE a.Name LIKE %s AND a.Owner_Id=%s AND (a.mis_deleted IS NULL OR a.mis_deleted = 0)
                """
                cursor.execute(query, (f"%{name_search}%", current_user_id))
                
            results = cursor.fetchall()
            cursor.close()
            conn.close()
            return results
        except Exception as e:
            st.error(f"❌ DB Error: {e}")
            return []

    def normalize_keys(record):
        return {
            "id": record.get("id"),
            "name": record.get("Name", ""),
            "phone": record.get("Phone", ""),
            "industry": record.get("Industry", ""),
            "rating": record.get("Rating", ""),
            "country": record.get("Country", ""),
            "active": record.get("Active", ""),
            "account_type": record.get("AccountType", ""),
            "owner_name": record.get("owner_name", "")
        }

    # ------------------- FORM BUILDER -------------------
    def build_account_fields(prefix="new", account=None):
        if account is None:
            account = {}

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Basic Information**")
            name = st.text_input("Company Name *", value=account.get("name", ""), key=f"name_{prefix}")
            
            AccountType = [""] + [
                "Business Partners", "Technology Partners", "Direct Customers", "Support Team", "Prospect",
                "Customer - Direct", "Customer - Channel", "Channel Partner / Reseller",
                "Installation Partner", "Technology Partner"
            ]
            account_type_index = AccountType.index(account.get("account_type", "")) if account.get("account_type") in AccountType else 0
            account_type = st.selectbox("Account Type *", AccountType, index=account_type_index, key=f"account_type_{prefix}")

            phone = st.text_input("Phone Number *", value=account.get("phone", ""), key=f"phone_{prefix}")

        with col2:
            st.markdown("**Additional Details**")
            Industry = [""] + [
                "Apparel", "Banking", "Biotechnology", "Chemicals", "Communications", "Construction",
                "Consulting", "Education", "Electronics", "Energy", "Engineering", "Entertainment",
                "Environmental", "Finance", "Food & Beverage", "Government", "Healthcare", "Hospitality",
                "Insurance", "Machinery", "Manufacturing", "Media", "Not For Profit", "Recreation",
                "Retail", "Shipping", "Technology", "Telecommunications", "Transportation", "Utilities",
                "Other"
            ]
            industry_index = Industry.index(account.get("industry", "")) if account.get("industry") in Industry else 0
            industry = st.selectbox("Industry", Industry, index=industry_index, key=f"industry_{prefix}")

            Rating = [""] + ["Hot", "Warm", "Cold"]
            rating_index = Rating.index(account.get("rating", "")) if account.get("rating") in Rating else 0
            rating = st.selectbox("Rating", Rating, index=rating_index, key=f"rating_{prefix}")

        col3, col4 = st.columns(2)
        with col3:
            country = st.text_input("Country", value=account.get("country", ""), key=f"country_{prefix}")
        with col4:
            Active = [""] + ["Yes", "No"]
            active_index = Active.index(account.get("active", "")) if account.get("active") in Active else 0
            active = st.selectbox("Active Status", Active, index=active_index, key=f"active_{prefix}")

        return {
            "name": name,
            "phone": phone,
            "industry": industry,
            "rating": rating,
            "country": country,
            "active": active,
            "account_type": account_type
        }

    # ------------------- TAB 1: SEARCH & EDIT -------------------
    with tab1:
        st.markdown("### Search Existing Accounts")
        search_col1, search_col2 = st.columns([4, 1])
        with search_col1:
            search_name = st.text_input("Enter account name to search", placeholder="Type company name here...", key="search_input")
        with search_col2:
            st.write("")
            st.write("")
            search_clicked = st.button("🔍 Search", use_container_width=True)
        
        if search_name or search_clicked:
            results = search_accounts(search_name)
            if results:
                st.success(f"✅ Found {len(results)} account record(s)")
                display_data = []
                for r in results:
                    display_data.append({
                        "Name": r["Name"],
                        "Phone": r["Phone"],
                        "Industry": r["Industry"],
                        "Rating": r["Rating"],
                        "Country": r["Country"],
                        "Active": r["Active"],
                        "Account Type": r["AccountType"],
                        "Owner": r.get("owner_name", f"User {r['Owner_Id']}")
                    })
                st.markdown("### 📊 Search Results")
                df = pd.DataFrame(display_data)
                st.dataframe(df, use_container_width=True, height=300)

                options = []
                for r in results:
                    owner_display = r.get('owner_name', f"User {r['Owner_Id']}")
                    option_text = f"{r['Name']} | {r['Phone']} | {r['Industry']} | Owner: {owner_display}"
                    options.append(option_text)
                
                selected_idx = st.selectbox("Select record to edit/delete", range(len(results)), format_func=lambda x: options[x])
                record_to_edit = normalize_keys(results[selected_idx])

                st.markdown("### ✏️ Edit Selected Account")
                with st.form(f"edit_form_{record_to_edit['id']}"):
                    updated_data = build_account_fields(prefix=f"edit_{record_to_edit['id']}", account=record_to_edit)
                    updated_data["id"] = record_to_edit["id"]

                    btn_col1, btn_col2 = st.columns([1, 1])
                    with btn_col1:
                        submitted = st.form_submit_button("💾 Update Record", use_container_width=True)
                    with btn_col2:
                        delete_clicked = st.form_submit_button("🗑️ Mark for Deletion", type="secondary", use_container_width=True)

                    if submitted:
                        success = upsert_account(**updated_data)
                        if success:
                            st.success("✅ Record updated successfully!")
                            time.sleep(1)
                            st.rerun()

                    if delete_clicked:
                        marked = mark_account_for_deletion(record_to_edit["id"])
                        if marked:
                            st.warning("⚠️ Record marked for deletion.")
                            time.sleep(1)
                            st.rerun()
            else:
                st.warning("🔍 No accounts found matching your search criteria.")

    # ------------------- TAB 2: ADD NEW ACCOUNT -------------------
    with tab2:
        st.markdown("### Create New Account")
        with st.form("new_form", clear_on_submit=True):
            new_account = build_account_fields(prefix="new")
            submit_col1, submit_col2, submit_col3 = st.columns([2, 1, 2])
            with submit_col2:
                submitted_new = st.form_submit_button("💾 Save New Account", type="primary", use_container_width=True)
            
            if submitted_new:
                if new_account["name"] and new_account["phone"] and new_account["account_type"]:
                    success = upsert_account(id=None, **new_account)
                    if success:
                        st.success("✅ New account successfully saved to database!")
                        time.sleep(1)
                        st.rerun()
                else:
                    st.error("❌ Please fill all required fields (marked with *)")

    # ------------------- TAB 3: BULK UPLOAD -------------------
    with tab3:
        st.markdown("### Upload Excel File for Bulk Account Insertion")
        st.markdown("Please upload an Excel file (.xlsx or .xls) with columns: **Name, Phone, Industry, Rating, Country, Active, AccountType**")

        uploaded_file = st.file_uploader("📁 Upload Excel File", type=["xlsx", "xls"])

        if uploaded_file is not None:
            try:
                df = pd.read_excel(uploaded_file)
                required_columns = ["Name", "Phone", "Industry", "Rating", "Country", "Active", "AccountType"]
                missing_cols = [col for col in required_columns if col not in df.columns]

                if missing_cols:
                    st.error(f"❌ Missing columns in Excel: {', '.join(missing_cols)}")
                else:
                    st.success(f"✅ File successfully read! Found {len(df)} records.")
                    st.dataframe(df, use_container_width=True, height=400)

                    if st.button("🚀 Upload All Records to Database", type="primary"):
                        try:
                            conn = get_connection_func()
                            cursor = conn.cursor()
                            insert_query = """
                                INSERT INTO Account
                                (Name, Phone, Industry, Rating, Country, Active, AccountType, Owner_Id, mis_deleted, mis_synced)
                                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 0, 0)
                            """
                            records_to_insert = [
                                (
                                    row["Name"],
                                    row["Phone"],
                                    row.get("Industry", ""),
                                    row.get("Rating", ""),
                                    row.get("Country", ""),
                                    row.get("Active", ""),
                                    row.get("AccountType", ""),
                                    current_user_id
                                )
                                for _, row in df.iterrows()
                            ]
                            cursor.executemany(insert_query, records_to_insert)
                            conn.commit()
                            cursor.close()
                            conn.close()

                            st.success(f"✅ Successfully inserted {len(df)} records into the database!")
                            time.sleep(2)
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Bulk insert failed: {e}")
            except Exception as e:
                st.error(f"❌ Failed to read Excel file: {e}")
