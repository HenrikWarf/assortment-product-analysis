"""
Delete test records to re-process with new schema.
"""
import os
from google.cloud import bigquery
from dotenv import load_dotenv

load_dotenv()

project_id = os.getenv('GOOGLE_CLOUD_PROJECT')
dataset_id = os.getenv('BIGQUERY_DATASET')
table_id = f"{project_id}.{dataset_id}.product_taxonomy"

client = bigquery.Client(project=project_id)

# Delete all existing records (so we can re-process with new fields)
query = f"""
DELETE FROM `{table_id}`
WHERE TRUE
"""

print(f"Deleting all records from {table_id}...")
result = client.query(query).result()

print("✓ All records deleted. Ready to re-process with new schema.")

