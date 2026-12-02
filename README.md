# Banking Fraud & Risk Analytics

An end-to-end analytics portfolio project using **24,386,900 synthetic card transactions** and **2,000 synthetic customer profiles**. Source CSVs land in Amazon S3, Snowflake reads them through external tables, dbt builds a tested star schema, and a six-page Power BI report explores fraud patterns and a transparent review score.


## Tech stack

<table>
  <tr>
    <td><strong>Data platform</strong><br />
      <img alt="Amazon S3" src="https://img.shields.io/badge/Amazon_S3-569A31?style=for-the-badge&amp;logo=amazons3&amp;logoColor=white" />
      <img alt="Snowflake" src="https://img.shields.io/badge/Snowflake-29B5E8?style=for-the-badge&amp;logo=snowflake&amp;logoColor=white" />
    </td>
    <td><strong>Transform &amp; test</strong><br />
      <img alt="dbt" src="https://img.shields.io/badge/dbt-FF694B?style=for-the-badge&amp;logo=dbt&amp;logoColor=white" />
      <img alt="pytest" src="https://img.shields.io/badge/pytest-0A9EDC?style=for-the-badge&amp;logo=pytest&amp;logoColor=white" />
      <img alt="Ruff" src="https://img.shields.io/badge/Ruff-D7FF64?style=for-the-badge&amp;logo=ruff&amp;logoColor=black" />
    </td>
    <td><strong>Orchestration</strong><br />
      <img alt="Apache Airflow" src="https://img.shields.io/badge/Apache_Airflow-017CEE?style=for-the-badge&amp;logo=apacheairflow&amp;logoColor=white" />
    </td>
  </tr>
  <tr>
    <td><strong>BI &amp; reporting</strong><br />
      <img alt="Power BI" src="https://img.shields.io/badge/Power_BI-F2C811?style=for-the-badge&amp;logo=powerbi&amp;logoColor=black" />
    </td>
    <td><strong>Runtime &amp; CI</strong><br />
      <img alt="Python" src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&amp;logo=python&amp;logoColor=white" />
      <img alt="Docker" src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&amp;logo=docker&amp;logoColor=white" />
      <img alt="GitHub Actions" src="https://img.shields.io/badge/GitHub_Actions-2088FF?style=for-the-badge&amp;logo=githubactions&amp;logoColor=white" />
    </td>
    <td><strong>Earlier iteration</strong><br />
      <img alt="PostgreSQL" src="https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&amp;logo=postgresql&amp;logoColor=white" />
      <img alt="Tableau" src="https://img.shields.io/badge/Tableau-E97627?style=for-the-badge&amp;logo=tableau&amp;logoColor=white" />
    </td>
  </tr>
</table>

```text
Kaggle synthetic CSVs → Amazon S3 → Snowflake external tables
                                     ↓
                          dbt staging + star schema
                                     ↓
                         Power BI DirectQuery report
```

## Explore the report

Open [Banking_Fraud_Risk_Analytics.pbip](dashboards/powerbi/Banking_Fraud_Risk_Analytics.pbip) in Power BI Desktop and connect with your own Snowflake credentials. The report source, semantic model, and [report guide](docs/powerbi/REPORT-GUIDE.md) are included; credentials, local Power BI state, and the full transaction files are excluded. Large Snowflake tables use DirectQuery. No scheduled refresh or warehouse resize is configured.

| Page | Decision it supports |
|---|---|
| Executive Overview | How much confirmed fraud occurred, and where is loss concentrated? |
| Time & Channel Analysis | When and through which channels does observed fraud rate rise? |
| Merchant & Geography | Which merchant categories and locations drive volume, rate, or loss? |
| Risk Score Evaluation | How do score cutoffs trade review volume against fraud capture? |
| High-Risk Review Queue | Which historical transactions carry the strongest rule indicators? |
| Pipeline Health & Data Quality | What is the latest Airflow/dbt run result, and what data checks support the reported numbers? |

The report uses the full historical dataset. Page 6 reads the latest Airflow/dbt run evidence and run history from Snowflake alongside persisted source-to-fact reconciliation and quality checks. Refreshing the report does not trigger a pipeline run. Read the [guide](docs/powerbi/REPORT-GUIDE.md) for KPI denominators, filter behavior, limitations, and opening instructions.

## Power BI screenshots

The screenshots show a synthetic portfolio demonstration. The Executive Overview is embedded below; links open the other report pages.

![Executive Overview — synthetic data](docs/powerbi/screenshots/01-executive-overview.png)

[Time & Channel](docs/powerbi/screenshots/02-time-and-channel.png) · [Merchant & Geography](docs/powerbi/screenshots/03-merchant-and-geography.png) · [Risk Score Evaluation](docs/powerbi/screenshots/04-risk-score-evaluation.png) · [High-Risk Review Queue](docs/powerbi/screenshots/05-high-risk-review-queue.png) · [Pipeline Health & Data Quality](docs/powerbi/screenshots/06-pipeline-health-data-quality.png)

## Key findings

| Metric | Full-data result |
|---|---:|
| Eligible transactions | 24,386,900 |
| Confirmed fraud transactions | 29,757 |
| Confirmed fraud rate | 0.122% |
| Confirmed fraud amount | $3,231,338.63 |
| Average confirmed fraud transaction | $108.59 |
| High-risk transactions | 174,007 (0.71%) |
| High-risk observed fraud rate | 1.9292% |
| Low-risk observed fraud rate | 0.0604% |

The high-risk tier's observed fraud rate is about **31.9×** the low-risk tier's rate. That supports a prioritization example, but the score is hand-authored, uncalibrated, and evaluated retrospectively. It is not a fraud probability or an automated decision rule. The dataset is synthetic and does not represent a real bank.

## Data pipeline and reproducibility

The transaction and user-profile data are identified in the project manifest as the **IBM Credit Card Transactions** dataset. The source files were obtained from Kaggle's [Credit Card Transactions dataset](https://www.kaggle.com/datasets/ealtman2019/credit-card-transactions), published by Erik Altman and collaborators. This project presents the data as a synthetic portfolio demonstration. Source CSVs are not included; consult the Kaggle listing for its current attribution and reuse terms before downloading or redistributing the data. The source bucket name is replaced with a placeholder in the public manifest and policy template.

Snowflake's `RAW.TRANSACTIONS_EXTERNAL` and `RAW.USERS_EXTERNAL` read the S3 objects directly. The [dbt project](dbt_project/README.md) handles typing and cleaning in staging, enriches transactions, and builds `FCT_TRANSACTIONS`, `DIM_DATE`, `DIM_TIME`, `DIM_CHANNEL`, `DIM_MERCHANT`, `DIM_USER`, and aggregate marts. The first full build passed 8 models and 39 tests. Before the native raw/clean bridge tables were removed, row-level parity matched all 24,386,900 transactions and 2,000 users with zero mismatches. The S3 files, stage, external tables, and `DATA_QUALITY_CHECKS` remain in place.

The dbt README documents local setup, least-privilege Snowflake access, model logic, and test commands. The full-data build is manual and on demand. Phase 6 adds offline pull-request checks, a four-task Airflow pipeline, reconciliation, and retained local/Snowflake run evidence; see the [operations runbook](docs/operations-runbook.md). The report displays evidence from the most recent recorded execution.

## Repository map

| Path | Contents |
|---|---|
| `dashboards/powerbi/Banking_Fraud_Risk_Analytics.pbip` | Power BI project entry point |
| `dashboards/powerbi/Banking_Fraud_Risk_Analytics.Report/` | Six-page report definition and theme |
| `dashboards/powerbi/Banking_Fraud_Risk_Analytics.SemanticModel/` | Relationships and DAX measures |
| `dbt_project/` | Snowflake transformation models and tests |
| `ops/`, `.github/workflows/` | Offline validation, source preflight, and manual orchestration source |
| `docs/powerbi/` | Report guide and six-page screenshot gallery |
| `data/` | Source manifest template; source data files are excluded |
| `tableau/`, `notebooks/`, `sql/` | Original PostgreSQL/Tableau iteration, kept as project history |
| `report/` | Original written analysis and archived report versions |

## Earlier project iteration

The [original written report](report/Banking%20Fraud%20Analytics%20Final%20Report.pdf), [Tableau workbook](tableau/dashboards.twb), notebook, and PostgreSQL SQL scripts document the project's first version. They use a local PostgreSQL database and sample/full CSV workflow separate from the current S3 → Snowflake → dbt → Power BI path. The Tableau screenshots remain in `tableau/Screenshots/` for historical comparison.

## Responsible use and limitations

- Confirmed fraud labels are known only retrospectively. Queue scores should not be described as real-time detection performance.
- Merchant rate rankings require at least 1,000 eligible transactions; rate and total loss answer different questions.
- The score uses selected rules, including an amount threshold estimated from this same dataset. Its observed lift is descriptive, not out-of-sample validation.
- Customer and financial attributes would require necessity, fairness, privacy, and regulatory review before any real-world use.
- This is a synthetic analytics demonstration, not a production fraud-decision system.

