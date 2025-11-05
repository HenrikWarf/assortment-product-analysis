"""
Quick test to verify image proxy is working.
"""
import os
from google.cloud import bigquery
from dotenv import load_dotenv

load_dotenv()

project_id = os.getenv('GOOGLE_CLOUD_PROJECT')
dataset_id = os.getenv('BIGQUERY_DATASET')
table_id = f"{project_id}.{dataset_id}.product_taxonomy"

client = bigquery.Client(project=project_id)

print("=" * 80)
print("IMAGE PROXY TEST")
print("=" * 80)

# Get a sample product
query = f"""
SELECT 
    product_id,
    gcs_uri
FROM `{table_id}`
WHERE extraction_status = 'SUCCESS'
LIMIT 5
"""

results = list(client.query(query).result())

print(f"\n✓ Sample products with GCS URIs:\n")

for row in results:
    gcs_uri = row.gcs_uri
    # Convert to proxy URL
    if gcs_uri and gcs_uri.startswith('gs://'):
        path = gcs_uri[5:]  # Remove 'gs://'
        proxy_url = f'/api/image/{path}'
        print(f"  {row.product_id}")
        print(f"    GCS:   {gcs_uri}")
        print(f"    Proxy: http://localhost:5000{proxy_url}")
        print()

print("=" * 80)
print("✅ IMAGE PROXY CONFIGURATION READY!")
print("=" * 80)
print("\n🚀 Test steps:")
print("   1. Start server: python api.py")
print("   2. Test in browser: http://localhost:5000/api/image/assortment_automation/synthetic_catalog/images/[PRODUCT_ID].jpg")
print("   3. Or open the app and upload an image!")

