import streamlit as st
import pandas as pd
import time
import mysql.connector

# ------------------- OPPORTUNITY MODULE -------------------
def run_opportunity(current_user_id, current_username, get_connection_func):

    # ---------- PAGE STYLING ----------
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
    .section-header {
        font-size: 1.8rem;
        font-weight: bold;
        margin-bottom: 1.5rem;
        color: #1f77b4;
        border-bottom: 2px solid #1f77b4;
        padding-bottom: 0.5rem;
    }
    </style>
    """, unsafe_allow_html=True)

    st.markdown('<div class="section-header">💼 OPPORTUNITY MANAGEMENT SYSTEM</div>', unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["🔍 Search & Edit Opportunities", "➕ Add New Opportunity"])

    # ---------- DATABASE HELPERS ----------
    def get_accounts():
        conn = get_connection_func()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, Name FROM Account WHERE mis_deleted = 0")
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return rows

    def get_users():
        conn = get_connection_func()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, username FROM users")
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return rows

    # ---------- CRUD FUNCTIONS ----------
    def upsert_opportunity(id, name, stage, amount, close_date, type_, lead_source,
                           probability, forecast_category, account_id, owner_id, description):
        try:
            conn = get_connection_func()
            cursor = conn.cursor()
            if id:
                query = """
                    UPDATE Opportunity SET
                    Name=%s, StageName=%s, Amount=%s, CloseDate=%s, Type=%s,
                    LeadSource=%s, Probability=%s, ForecastCategory=%s,
                    AccountId=%s, Owner_Id=%s, Description=%s
                    WHERE id=%s
                """
                cursor.execute(query, (name, stage, amount, close_date, type_, lead_source,
                                       probability, forecast_category, account_id, owner_id,
                                       description, id))
            else:
                query = """
                    INSERT INTO Opportunity
                    (Name, StageName, Amount, CloseDate, Type, LeadSource,
                    Probability, ForecastCategory, AccountId, Owner_Id, Description, mis_deleted)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,0)
                """
                cursor.execute(query, (name, stage, amount, close_date, type_, lead_source,
                                       probability, forecast_category, account_id, current_user_id,
                                       description))
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except Exception as e:
            st.error(f"❌ DB Error: {e}")
            return False

    def mark_opportunity_for_deletion(id):
        try:
            conn = get_connection_func()
            cursor = conn.cursor()
            cursor.execute("UPDATE Opportunity SET mis_deleted = 1 WHERE id=%s", (id,))
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except Exception as e:
            st.error(f"❌ DB Error: {e}")
            return False

    def search_opportunities(name_search):
        try:
            conn = get_connection_func()
            cursor = conn.cursor(dictionary=True)
            if current_username.lower() == "admin":
                query = """
                    SELECT o.*, a.Name as AccountName, u.username as OwnerName
                    FROM Opportunity o
                    LEFT JOIN Account a ON o.AccountId = a.id
                    LEFT JOIN users u ON o.Owner_Id = u.id
                    WHERE o.Name LIKE %s AND (o.mis_deleted = 0 OR o.mis_deleted IS NULL)
                """
                cursor.execute(query, (f"%{name_search}%",))
            else:
                query = """
                    SELECT o.*, a.Name as AccountName, u.username as OwnerName
                    FROM Opportunity o
                    LEFT JOIN Account a ON o.AccountId = a.id
                    LEFT JOIN users u ON o.Owner_Id = u.id
                    WHERE o.Name LIKE %s AND o.Owner_Id=%s AND (o.mis_deleted = 0 OR o.mis_deleted IS NULL)
                """
                cursor.execute(query, (f"%{name_search}%", current_user_id))
            results = cursor.fetchall()
            cursor.close()
            conn.close()
            return results
        except Exception as e:
            st.error(f"❌ DB Error: {e}")
            return []

    # ---------- FORM BUILDER ----------
    def build_opportunity_fields(prefix="new", opp=None):
        if opp is None:
            opp = {}

        accounts = get_accounts()
        account_options = [""] + [a["Name"] for a in accounts]
        account_map = {a["Name"]: a["id"] for a in accounts}
        account_index = account_options.index(opp.get("AccountName", "")) if opp.get("AccountName", "") in account_options else 0

        owners = get_users()
        owner_options = [""] + [u["username"] for u in owners]
        owner_map = {u["username"]: u["id"] for u in owners}
        owner_index = owner_options.index(opp.get("OwnerName", "")) if opp.get("OwnerName", "") in owner_options else 0

        col1, col2, col3 = st.columns(3)

        with col1:
            name = st.text_input("Opportunity Name *", value=opp.get("Name", ""), key=f"name_{prefix}")

            stage_options = ["", "Prospecting", "Qualification", "Needs Analysis", "Value Proposition",
                             "Id. Decision Makers", "Perception Analysis", "Proposal/Price Quote",
                             "Negotiation/Review", "Closed Won", "Closed Lost"]
            stage_index = stage_options.index(opp.get("StageName", "")) if opp.get("StageName", "") in stage_options else 0
            stage = st.selectbox("Stage *", stage_options, index=stage_index, key=f"stage_{prefix}")

            type_options = ["", "New Customer", "Existing Customer - Replacement", "Existing Customer - Upgrade",
                            "Existing Customer - Expansion"]
            type_index = type_options.index(opp.get("Type", "")) if opp.get("Type", "") in type_options else 0
            type_ = st.selectbox("Type", type_options, index=type_index, key=f"type_{prefix}")

        with col2:
            lead_sources = ["", "Web", "Phone Inquiry", "Partner Referral", "Purchased List", "Other"]
            lead_source_index = lead_sources.index(opp.get("LeadSource", "")) if opp.get("LeadSource", "") in lead_sources else 0
            lead_source = st.selectbox("Lead Source", lead_sources, index=lead_source_index, key=f"ls_{prefix}")

            probability = st.number_input("Probability (%)", min_value=0.0, max_value=100.0,
                                          value=float(opp.get("Probability", 0.0)), key=f"prob_{prefix}")

            forecast_categories = ["", "Pipeline", "Best Case", "Commit", "Omitted", "Closed"]
            fc_index = forecast_categories.index(opp.get("ForecastCategory", "")) if opp.get("ForecastCategory", "") in forecast_categories else 0
            forecast_category = st.selectbox("Forecast Category", forecast_categories, index=fc_index, key=f"fc_{prefix}")

        with col3:
            amount = st.number_input("Amount", min_value=0.0, value=float(opp.get("Amount", 0.0)), key=f"amt_{prefix}")
            close_date = st.date_input("Close Date", value=opp.get("CloseDate", None), key=f"cd_{prefix}")
            account_name = st.selectbox("Account Name", account_options, index=account_index, key=f"acc_{prefix}")
            owner_name = st.selectbox("Owner", owner_options, index=owner_index, key=f"own_{prefix}")

        description = st.text_area("Description", value=opp.get("Description", ""), key=f"desc_{prefix}")

        return {
            "name": name,
            "stage": stage,
            "amount": amount,
            "close_date": close_date,
            "type_": type_,
            "lead_source": lead_source,
            "probability": probability,
            "forecast_category": forecast_category,
            "account_id": account_map.get(account_name),
            "owner_id": owner_map.get(owner_name),
            "description": description
        }

    # ---------- TAB 1: SEARCH & EDIT ----------
    with tab1:
        st.markdown("### Search Existing Opportunities")
        search_col1, search_col2 = st.columns([4, 1])
        with search_col1:
            search_name = st.text_input("Enter opportunity name", placeholder="Type name here...", key="search_input")
        with search_col2:
            st.write("")
            st.write("")
            search_clicked = st.button("🔍 Search", width="stretch")

        if search_name or search_clicked:
            results = search_opportunities(search_name)
            if results:
                st.success(f"✅ Found {len(results)} record(s)")
                df = pd.DataFrame(results)
                st.dataframe(df, width="stretch", height=300)

                options = [f"{r['Name']} | {r['StageName']} | {r.get('AccountName','')}" for r in results]
                selected_idx = st.selectbox("Select record to edit/delete", range(len(results)),
                                            format_func=lambda x: options[x])
                record_to_edit = results[selected_idx]

                st.markdown("### ✏️ Edit Selected Opportunity")
                with st.form(f"edit_form_{record_to_edit['id']}"):
                    updated = build_opportunity_fields(prefix=f"edit_{record_to_edit['id']}", opp=record_to_edit)
                    updated["id"] = record_to_edit["id"]

                    colA, colB = st.columns(2)
                    with colA:
                        submitted = st.form_submit_button("💾 Update", width="stretch")
                    with colB:
                        delete_clicked = st.form_submit_button("🗑️ Delete", type="secondary", width="stretch")

                    if submitted:
                        if updated["name"] and updated["stage"]:
                            success = upsert_opportunity(**updated)
                            if success:
                                st.success("✅ Record updated successfully!")
                                time.sleep(1)
                                st.rerun()
                        else:
                            st.error("❌ Please fill required fields.")
                    if delete_clicked:
                        if mark_opportunity_for_deletion(record_to_edit["id"]):
                            st.warning("⚠️ Record marked for deletion.")
                            time.sleep(1)
                            st.rerun()
            else:
                st.warning("🔍 No records found.")

    # ---------- TAB 2: ADD NEW ----------
    with tab2:
        st.markdown("### Create New Opportunity")
        with st.form("new_form", clear_on_submit=True):
            new_data = build_opportunity_fields(prefix="new")
            submit_col1, submit_col2, submit_col3 = st.columns([2, 1, 2])
            with submit_col2:
                submitted_new = st.form_submit_button("💾 Save New Opportunity", width="stretch", type="primary")

            if submitted_new:
                if new_data["name"] and new_data["stage"]:
                    success = upsert_opportunity(id=None, **new_data)
                    if success:
                        st.success("✅ New opportunity successfully saved!")
                        time.sleep(1)
                        st.rerun()
                else:
                    st.error("❌ Please fill all required fields (marked with *)")
