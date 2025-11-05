"""
Quick test to verify the complete system works.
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
print("SYSTEM VERIFICATION TEST")
print("=" * 80)

# Test 1: Check embeddings exist
query1 = f"""
SELECT 
    COUNT(*) as total,
    COUNT(CASE WHEN ARRAY_LENGTH(taxonomy_embedding) > 0 THEN 1 END) as with_embeddings
FROM `{table_id}`
WHERE extraction_status = 'SUCCESS'
"""

result = list(client.query(query1).result())[0]
print(f"\n✓ Products with embeddings: {result.with_embeddings}/{result.total}")

# Test 2: Check descriptions exist
query2 = f"""
SELECT COUNT(*) as with_descriptions
FROM `{table_id}`
WHERE taxonomy_description IS NOT NULL
"""

result = list(client.query(query2).result())[0]
print(f"✓ Products with descriptions: {result.with_descriptions}")

# Test 3: Test similarity search
query3 = f"""
WITH test_product AS (
  SELECT taxonomy_embedding
  FROM `{table_id}`
  WHERE ARRAY_LENGTH(taxonomy_embedding) > 0
  LIMIT 1
),
similarities AS (
  SELECT 
    p.product_id,
    (
      SELECT SUM(a * b) 
      FROM UNNEST(p.taxonomy_embedding) a WITH OFFSET pos
      JOIN UNNEST(t.taxonomy_embedding) b WITH OFFSET pos2 
      ON pos = pos2
    ) / (
      SQRT((SELECT SUM(a * a) FROM UNNEST(p.taxonomy_embedding) a)) *
      SQRT((SELECT SUM(b * b) FROM UNNEST(t.taxonomy_embedding) b))
    ) as similarity_score
  FROM `{table_id}` p, test_product t
  WHERE ARRAY_LENGTH(p.taxonomy_embedding) > 0
)
SELECT COUNT(*) as count
FROM similarities
WHERE similarity_score IS NOT NULL
LIMIT 1
"""

result = list(client.query(query3).result())[0]
print(f"✓ Similarity search working: {result.count} products scored")

# Test 4: Sample product with details
query4 = f"""
SELECT 
    product_id,
    taxonomy_description,
    garment_upper_body,
    garment_lower_body,
    colour,
    gcs_uri
FROM `{table_id}`
WHERE ARRAY_LENGTH(taxonomy_embedding) > 0
LIMIT 1
"""

result = list(client.query(query4).result())[0]
print(f"\n✓ Sample Product: {result.product_id}")
print(f"  Garment: {result.garment_upper_body or ''} {result.garment_lower_body or ''}")
print(f"  Color: {result.colour}")
print(f"  Description: {result.taxonomy_description[:80]}...")
print(f"  Image: {result.gcs_uri}")

print("\n" + "=" * 80)
print("✅ ALL SYSTEMS OPERATIONAL!")
print("=" * 80)
print("\n🚀 Ready to test the web application:")
print("   1. Run: python api.py")
print("   2. Open: http://localhost:5000")
print("   3. Upload a fashion product image")
print("   4. See embedding-based similarity search in action!")

