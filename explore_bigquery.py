"""
Script to explore the BigQuery table structure and understand the data.
"""
import os
from google.cloud import bigquery
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize BigQuery client
project_id = os.getenv('GOOGLE_CLOUD_PROJECT')
dataset_id = os.getenv('BIGQUERY_DATASET')
table_id = os.getenv('BIGQUERY_TABLE')

client = bigquery.Client(project=project_id)

# Get table reference
table_ref = f"{project_id}.{dataset_id}.{table_id}"

print(f"Exploring table: {table_ref}\n")

# Get table schema
table = client.get_table(table_ref)
print("=" * 80)
print("TABLE SCHEMA:")
print("=" * 80)
for field in table.schema:
    print(f"  {field.name:30s} {field.field_type:15s} {field.mode:10s}")

print(f"\nTotal rows: {table.num_rows:,}")
print(f"Table size: {table.num_bytes / (1024**2):.2f} MB\n")

# Query to see sample data
sample_query = f"""
SELECT *
FROM `{table_ref}`
LIMIT 5
"""

print("=" * 80)
print("SAMPLE DATA (First 5 rows):")
print("=" * 80)

results = client.query(sample_query).result()

for row in results:
    print("\n" + "-" * 80)
    for key, value in row.items():
        print(f"  {key:30s}: {value}")

# Count total records
count_query = f"""
SELECT COUNT(*) as total
FROM `{table_ref}`
"""
count_result = client.query(count_query).result()
for row in count_result:
    print(f"\n\nTotal records in table: {row['total']:,}")

# Check for image columns
print("\n" + "=" * 80)
print("CHECKING FOR IMAGE-RELATED COLUMNS:")
print("=" * 80)
image_related_fields = [field for field in table.schema if 'image' in field.name.lower() or 'url' in field.name.lower() or 'photo' in field.name.lower()]
if image_related_fields:
    for field in image_related_fields:
        print(f"  Found: {field.name} ({field.field_type})")
else:
    print("  No obvious image-related columns found.")
    print("  All columns:")
    for field in table.schema:
        print(f"    - {field.name}")

