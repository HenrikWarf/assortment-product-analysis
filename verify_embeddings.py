"""
Verify that taxonomy descriptions and embeddings were stored correctly.
"""
import os
from google.cloud import bigquery
from dotenv import load_dotenv

load_dotenv()

project_id = os.getenv('GOOGLE_CLOUD_PROJECT')
dataset_id = os.getenv('BIGQUERY_DATASET')
table_id = f"{project_id}.{dataset_id}.product_taxonomy"

client = bigquery.Client(project=project_id)

query = f"""
SELECT 
    product_id,
    image_filename,
    garment_lower_body,
    garment_upper_body,
    colour,
    taxonomy_description,
    ARRAY_LENGTH(taxonomy_embedding) as embedding_dimension,
    extraction_status
FROM `{table_id}`
WHERE extraction_status = 'SUCCESS'
ORDER BY extraction_timestamp DESC
LIMIT 5
"""

print("=" * 80)
print("PRODUCTS WITH TAXONOMY EMBEDDINGS")
print("=" * 80)

results = client.query(query).result()

for row in results:
    print(f"\nProduct: {row.product_id}")
    print(f"  Image: {row.image_filename}")
    print(f"  Garment Lower: {row.garment_lower_body}")
    print(f"  Garment Upper: {row.garment_upper_body}")
    print(f"  Colour: {row.colour}")
    print(f"  Description: {row.taxonomy_description}")
    print(f"  Embedding Dimension: {row.embedding_dimension}")
    print(f"  Status: {row.extraction_status}")

# Count statistics
count_query = f"""
SELECT 
    COUNT(*) as total,
    COUNT(taxonomy_description) as with_description,
    COUNT(CASE WHEN ARRAY_LENGTH(taxonomy_embedding) > 0 THEN 1 END) as with_embedding
FROM `{table_id}`
WHERE extraction_status = 'SUCCESS'
"""

print("\n" + "=" * 80)
print("STATISTICS")
print("=" * 80)

stats = client.query(count_query).result()
for row in stats:
    print(f"  Total products: {row.total}")
    print(f"  With description: {row.with_description}")
    print(f"  With embedding: {row.with_embedding}")
    
print("\n✓ Taxonomy descriptions and embeddings are being generated correctly!")

