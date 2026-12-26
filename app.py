import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import requests
from io import BytesIO

# Page Configuration
st.set_page_config(
    page_title="Financial Anomaly Detection Pipeline",
    page_icon="📊",
    layout="wide"
)

sns.set_theme(style="whitegrid")

# ==========================================
# HELPER FUNCTIONS
# ==========================================
@st.cache_data(ttl=3600)
def get_live_fx_rates():
    """Fetches live EUR exchange rates from Frankfurter API with fallback."""
    fallback_rates = {'EUR': 1.0000, 'USD': 0.9337, 'GBP': 1.1955}
    try:
        response = requests.get("https://frankfurter.app", timeout=4)
        usd_to_eur = response.json()['rates']['EUR']
        
        response_gbp = requests.get("https://frankfurter.app", timeout=4)
        gbp_to_eur = response_gbp.json()['rates']['EUR']
        
        return {'EUR': 1.0000, 'USD': round(usd_to_eur, 4), 'GBP': round(gbp_to_eur, 4)}, True
    except Exception:
        return fallback_rates, False

def generate_dirty_financial_data(num_records=1000):
    np.random.seed(42)
    vendors = ['CloudTech Solutions', 'Global Logistics Ltd', 'Apex Office Supplies', 
               'EuroSoft Systems', 'Prime Consulting', 'Delta Energy Corp']
    departments = ['IT', 'Operations', 'HR', 'Marketing', 'Finance']
    currencies = ['EUR', 'USD', 'GBP']
    
    data = {
        'Invoice_ID': [f'INV-{10000 + i}' for i in range(num_records)],
        'Vendor': np.random.choice(vendors, num_records),
        'Department': np.random.choice(departments, num_records),
        'Amount': np.round(np.random.normal(loc=2500, scale=600, size=num_records), 2),
        'Currency': np.random.choice(currencies, num_records, p=[0.6, 0.3, 0.1]),
        'Transaction_Date': pd.date_range(start='2025-01-01', periods=num_records, freq='6h').strftime('%Y-%m-%d').tolist()
    }
    df = pd.DataFrame(data)
    
    # Introduce dirty data issues
    df.loc[10:50, 'Transaction_Date'] = '15/03/2025'
    df.loc[51:80, 'Transaction_Date'] = '04-22-2025'
    df.loc[100:125, 'Amount'] = np.nan
    df.loc[200:210, 'Vendor'] = np.nan
    df.loc[300:305, 'Amount'] = -450.00
    
    anomaly_indices = [45, 150, 320, 510, 740, 890, 950]
    anomaly_amounts = [18500.00, 24900.50, 42000.00, 15750.00, 31200.00, 55000.00, 19800.00]
    df.loc[anomaly_indices, 'Amount'] = anomaly_amounts
    
    duplicates = df.iloc[5:20].copy()
    df = pd.concat([df, duplicates], ignore_index=True)
    return df

def process_pipeline(df, fx_rates, z_threshold, iqr_multiplier):
    initial_rows = len(df)
    df_cleaned = df.drop_duplicates(subset=['Invoice_ID'], keep='first').copy()
    duplicates_removed = initial_rows - len(df_cleaned)
    
    df_cleaned['Transaction_Date'] = pd.to_datetime(df_cleaned['Transaction_Date'], format='mixed', dayfirst=True, errors='coerce')
    df_cleaned['Vendor'] = df_cleaned['Vendor'].fillna('Unknown_Vendor')
    
    df_cleaned['FX_Rate_to_EUR'] = df_cleaned['Currency'].map(fx_rates).fillna(1.0)
    df_cleaned['Amount_EUR'] = np.round(df_cleaned['Amount'] * df_cleaned['FX_Rate_to_EUR'], 2)
    
    df_cleaned['Amount_EUR'] = df_cleaned.groupby('Vendor')['Amount_EUR'].transform(lambda x: x.fillna(x.median()))
    df_cleaned['Amount_EUR'] = df_cleaned['Amount_EUR'].fillna(df_cleaned['Amount_EUR'].median())
    df_cleaned['Amount'] = df_cleaned['Amount'].fillna(np.round(df_cleaned['Amount_EUR'] / df_cleaned['FX_Rate_to_EUR'], 2))
    
    negative_entries = df_cleaned[df_cleaned['Amount_EUR'] <= 0].copy()
    negative_entries['Anomaly_Reason'] = 'Invalid Negative/Zero Amount'
    
    df_valid = df_cleaned[df_cleaned['Amount_EUR'] > 0].copy()
    
    Q1 = df_valid['Amount_EUR'].quantile(0.25)
    Q3 = df_valid['Amount_EUR'].quantile(0.75)
    IQR = Q3 - Q1
    upper_bound_iqr = Q3 + iqr_multiplier * IQR
    
    mean_val = df_valid['Amount_EUR'].mean()
    std_val = df_valid['Amount_EUR'].std()
    df_valid['Z_Score'] = (df_valid['Amount_EUR'] - mean_val) / std_val
    
    outliers = df_valid[(df_valid['Amount_EUR'] > upper_bound_iqr) | (df_valid['Z_Score'].abs() > z_threshold)].copy()
    outliers['Anomaly_Reason'] = outliers.apply(
        lambda row: f"High Value Outlier (Z-Score: {row['Z_Score']:.2f}, IQR Limit: {upper_bound_iqr:.2f} EUR)", axis=1
    )
    
    audit_report = pd.concat([negative_entries, outliers], ignore_index=True)
    stats = {
        "initial_rows": initial_rows,
        "duplicates_removed": duplicates_removed,
        "valid_count": len(df_valid),
        "anomaly_count": len(audit_report),
        "upper_bound_iqr": upper_bound_iqr
    }
    return df_valid, audit_report, stats

def convert_df_to_excel(df_valid, audit_report):
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df_valid.to_excel(writer, sheet_name='Cleaned_Transactions', index=False)
        audit_report.to_excel(writer, sheet_name='Flagged_Anomalies', index=False)
    return output.getvalue()

# ==========================================
# STREAMLIT UI LAYOUT
# ==========================================
st.title("📊 Financial Data Cleaning & Multi-Currency Anomaly Detection")
st.markdown("Automated ETL & Auditing Pipeline: **Deduplication • EUR FX Normalization • IQR & Z-Score Outlier Detection**")

# Sidebar Controls
st.sidebar.header("⚙️ Pipeline Configuration")

data_source = st.sidebar.radio(
    "1. Select Data Source:",
    ["Generate Synthetic ERP Data", "Upload Custom CSV / Excel"]
)

if data_source == "Generate Synthetic ERP Data":
    num_records = st.sidebar.slider("Number of Raw Records:", min_value=200, max_value=5000, value=1000, step=100)
    raw_df = generate_dirty_financial_data(num_records)
else:
    uploaded_file = st.sidebar.file_uploader("Upload CSV or Excel File", type=["csv", "xlsx"])
    if uploaded_file is not None:
        raw_df = pd.read_csv(uploaded_file) if uploaded_file.name.endswith('.csv') else pd.read_excel(uploaded_file)
    else:
        st.info("👈 Please upload a file containing `Invoice_ID`, `Vendor`, `Amount`, `Currency`, and `Transaction_Date` columns, or switch to Synthetic Data.")
        st.stop()

st.sidebar.subheader("2. FX Normalization (Base: EUR)")
use_live_fx = st.sidebar.checkbox("Fetch Live ECB FX Rates (API)", value=True)
if use_live_fx:
    fx_rates, is_live = get_live_fx_rates()
    if is_live:
        st.sidebar.success(f"Live Rates: 1 USD = {fx_rates['USD']} EUR | 1 GBP = {fx_rates['GBP']} EUR")
    else:
        st.sidebar.warning("API unreachable. Using fallback FX rates.")
else:
    fx_rates = {'EUR': 1.0000, 'USD': 0.9337, 'GBP': 1.1955}
    st.sidebar.info(f"Static Rates: 1 USD = {fx_rates['USD']} EUR | 1 GBP = {fx_rates['GBP']} EUR")

st.sidebar.subheader("3. Anomaly Detection Thresholds")
z_threshold = st.sidebar.slider("Z-Score Threshold (|Z|):", min_value=1.5, max_value=5.0, value=3.0, step=0.1)
iqr_multiplier = st.sidebar.slider("IQR Multiplier:", min_value=1.0, max_value=3.0, value=1.5, step=0.1)

# Execute Pipeline
df_valid, audit_report, stats = process_pipeline(raw_df, fx_rates, z_threshold, iqr_multiplier)

# KPI Metrics Row
col1, col2, col3, col4 = st.columns(4)
col1.metric("Raw Records Loaded", f"{stats['initial_rows']:,}")
col2.metric("Duplicates Removed", f"{stats['duplicates_removed']:,}")
col3.metric("Clean Valid Transactions", f"{stats['valid_count']:,}")
col4.metric("Flagged Anomalies", f"{stats['anomaly_count']:,}", delta="Requires Audit", delta_color="inverse")

st.divider()

# Visualization & Audit Table
tab1, tab2, tab3 = st.tabs(["📈 Anomaly Visualization", "🚨 Flagged Audit Report", "✅ Cleaned Dataset"])

with tab1:
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.scatter(df_valid['Transaction_Date'], df_valid['Amount_EUR'], alpha=0.5, label='Normal Transactions (EUR)', color='#2b5c8f')
    
    high_outliers = audit_report[audit_report['Amount_EUR'] > 0]
    ax.scatter(high_outliers['Transaction_Date'], high_outliers['Amount_EUR'], color='#d9534f', s=80, label='Flagged Anomalies (Outliers)', zorder=5)
    
    ax.axhline(stats['upper_bound_iqr'], color='#f0ad4e', linestyle='--', linewidth=2, label=f"IQR Upper Threshold ({stats['upper_bound_iqr']:.2f} EUR)")
    ax.set_title('Normalized EUR Transaction Distribution & Outlier Detection', fontsize=13, fontweight='bold')
    ax.set_xlabel('Transaction Date')
    ax.set_ylabel('Transaction Amount (EUR)')
    ax.legend()
    plt.tight_layout()
    st.pyplot(fig)

with tab2:
    st.subheader(f"Flagged Suspicious Transactions ({len(audit_report)} Records)")
    st.dataframe(audit_report, use_container_width=True)

with tab3:
    st.subheader(f"Standardized & Validated Transactions ({len(df_valid)} Records)")
    st.dataframe(df_valid.head(100), use_container_width=True)

# Export Section
st.divider()
excel_data = convert_df_to_excel(df_valid, audit_report)
st.download_button(
    label="📥 Download Full Excel Audit Report (.xlsx)",
    data=excel_data,
    file_name="Financial_Audit_Summary.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)
