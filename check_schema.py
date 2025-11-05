"""Check current BigQuery table schema."""
import os
from google.cloud import bigquery
from dotenv import load_dotenv

load_dotenv()

project_id = os.getenv('GOOGLE_CLOUD_PROJECT')
dataset_id = os.getenv('BIGQUERY_DATASET')
table_id = f"{project_id}.{dataset_id}.product_taxonomy"

client = bigquery.Client(project=project_id)
table = client.get_table(table_id)

print(f"Table: {table_id}")
print(f"Total fields: {len(table.schema)}\n")

print("Last 5 fields:")
for field in table.schema[-5:]:
    print(f"  - {field.name:30s} {field.field_type:15s} {field.mode}")

