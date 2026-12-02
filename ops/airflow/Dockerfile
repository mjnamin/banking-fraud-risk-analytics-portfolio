FROM apache/airflow:3.4.0-python3.12

COPY --chown=airflow:0 dbt_project/requirements.txt /tmp/dbt-requirements.txt
RUN pip install --no-cache-dir "apache-airflow==3.4.0" \
    -r /tmp/dbt-requirements.txt \
    "boto3==1.43.117" \
    "snowflake-connector-python>=4,<6"
