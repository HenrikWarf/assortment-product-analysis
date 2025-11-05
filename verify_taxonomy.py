"""
Verify extracted taxonomy data in BigQuery.
"""
import os
from google.cloud import bigquery
from dotenv import load_dotenv

load_dotenv()

project_id = os.getenv('GOOGLE_CLOUD_PROJECT')
dataset_id = os.getenv('BIGQUERY_DATASET')

client = bigquery.Client(project=project_id)

table_id = f"{project_id}.{dataset_id}.product_taxonomy"

# Query to check extracted data
query = f"""
SELECT 
    product_id,
    image_filename,
    garment_upper_body,
    garment_lower_body,
    garment_full_body,
    shoes,
    style,
    fit,
    colour,
    colour_values,
    extraction_status,
    error_message
FROM `{table_id}`
ORDER BY extraction_timestamp DESC
LIMIT 5
"""

print("=" * 80)
print("EXTRACTED TAXONOMY DATA - LATEST 5 RECORDS")
print("=" * 80)

results = client.query(query).result()

for row in results:
    print(f"\nProduct: {row.product_id}")
    print(f"  Image: {row.image_filename}")
    print(f"  Status: {row.extraction_status}")
    
    if row.extraction_status == 'SUCCESS':
        print(f"  Garment Upper: {row.garment_upper_body}")
        print(f"  Garment Lower: {row.garment_lower_body}")
        print(f"  Garment Full: {row.garment_full_body}")
        print(f"  Shoes: {row.shoes}")
        print(f"  Style: {row.style}")
        print(f"  Fit: {row.fit}")
        print(f"  Colour: {row.colour}")
        print(f"  Colour Values: {row.colour_values}")
    else:
        print(f"  Error: {row.error_message}")

# Count statistics
count_query = f"""
SELECT 
    extraction_status,
    COUNT(*) as count
FROM `{table_id}`
GROUP BY extraction_status
"""

print("\n" + "=" * 80)
print("EXTRACTION STATISTICS")
print("=" * 80)

count_results = client.query(count_query).result()
for row in count_results:
    print(f"  {row.extraction_status}: {row.count}")

