"""
Update BigQuery table schema to add taxonomy description and embedding columns.
"""
import os
from google.cloud import bigquery
from dotenv import load_dotenv

load_dotenv()

project_id = os.getenv('GOOGLE_CLOUD_PROJECT')
dataset_id = os.getenv('BIGQUERY_DATASET')
table_id = f"{project_id}.{dataset_id}.product_taxonomy"

client = bigquery.Client(project=project_id)

print(f"Updating schema for {table_id}...")

# Get current table
table = client.get_table(table_id)

# Add new fields to existing schema
new_fields = [
    bigquery.SchemaField("taxonomy_description", "STRING", mode="NULLABLE", 
                        description="Text description generated from taxonomy values"),
    bigquery.SchemaField("taxonomy_embedding", "FLOAT64", mode="REPEATED", 
                        description="Embedding vector from taxonomy description"),
]

# Combine with existing schema
new_schema = list(table.schema) + new_fields
table.schema = new_schema

# Update the table
table = client.update_table(table, ["schema"])

print("✓ Successfully added new columns:")
print("  - taxonomy_description (STRING)")
print("  - taxonomy_embedding (FLOAT64 REPEATED)")
print(f"\nTotal fields: {len(table.schema)}")

