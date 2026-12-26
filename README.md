# Financial Data Cleaning & Multi-Currency Anomaly Detection Pipeline
[Streamlit App](https://financial-anomaly-detection-pipeline-vrybczrmeeh2h8pkhwdvyb.streamlit.app/)

An end-to-end automated data engineering and financial auditing pipeline built in Python. This project simulates messy enterprise ERP/accounting transactions, performs multi-step data cleaning, normalizes mixed currencies into a single base currency (**EUR**), detects statistical outliers using **IQR** and **Z-Score** methods, and generates audit-ready Excel/CSV reports and visualizations.

---

## Visual Output: Anomaly Detection Chart

![Financial Anomaly Detection Chart](anomaly_detection_chart.png)

---

## Project Overview

In enterprise financial auditing, raw transaction exports often suffer from inconsistent date formats, duplicate entries, missing values, and multi-currency distortion. Evaluating raw amounts without FX normalization can cause high-value anomalies in stronger currencies (e.g., GBP) to go undetected.

This pipeline solves these challenges through four automated stages:
1. **Synthetic Dirty Data Generation:** Simulates 1,000+ ERP invoice records containing intentional data quality issues and injected fraud/billing anomalies.
2. **Data Cleaning & Currency Normalization:** Deduplicates records, standardizes mixed date formats to ISO `YYYY-MM-DD`, converts `USD` and `GBP` transactions to `EUR`, and imputes missing values using vendor-level EUR medians.
3. **Statistical Anomaly Detection:** Flags invalid negative/zero accounting entries and identifies high-value outliers exceeding Interquartile Range (`IQR`) upper bounds or `Z-Score` thresholds (`|Z| > 3.0`).
4. **Automated Reporting & Visualization:** Exports cleaned datasets and audit logs to multi-sheet Excel (`Financial_Audit_Summary.xlsx`) and CSV files, alongside a high-resolution scatter plot (`anomaly_detection_chart.png`).

---

## Key Audit Finding: Why FX Normalization Matters

During testing, normalizing all currencies to **EUR** uncovered a hidden high-value outlier that was missed when evaluating raw nominal amounts:
* **Invoice ID:** `INV-10021` (`CloudTech Solutions`)
* **Raw Amount:** `3,451.82 GBP` *(Appeared below the nominal outlier threshold)*
* **Normalized Amount:** `4,126.65 EUR` *(Exceeded the EUR IQR upper bound and was successfully flagged)*

---

## Repository Structure

```text
├── app.py                            # Interactive Streamlit web dashboard
├── financial_audit_pipeline.py       # Main Python script
├── financial_audit_pipeline.ipynb    # Jupyter/Colab notebook with execution outputs
├── anomaly_detection_chart.png       # Visual distribution of normal vs. flagged items
├── requirements.txt                  # Required Python dependencies
├── README.md                         # Project documentation
└── outputs/                          # Generated locally upon script execution
    ├── Financial_Audit_Summary.xlsx  # Multi-sheet Excel audit workbook
    ├── cleaned_financial_transactions.csv
    └── anomaly_audit_report.csv
```

---

## Getting Started

### Prerequisites
Ensure you have Python 3.8 or higher installed.

### Installation
1. Clone the repository:
   ```bash
   git clone https://github.com/guvengokhan/financial-anomaly-detection-pipeline.git
   cd financial-anomaly-detection-pipeline
   ```
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Usage
Run the main pipeline script:
```bash
python financial_audit_pipeline.py
```
Launch the interactive Streamlit web dashboard:
```bash
streamlit run app.py
```

---

## Technologies Used
* **Python 3**
* **Pandas & NumPy:** Data manipulation, deduplication, FX mapping, and vendor-level median imputation.
* **Matplotlib & Seaborn:** Automated visualization of transaction distributions and IQR thresholds.
* **OpenPyXL:** Multi-sheet Excel report generation.
* **Streamlit:** Interactive web dashboard for exploring anomalies and audit summaries.

