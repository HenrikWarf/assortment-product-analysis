"""
Test semantic similarity search using embeddings.
Find products similar to a given product based on taxonomy embeddings.
"""
import os
from google.cloud import bigquery
from dotenv import load_dotenv

load_dotenv()

project_id = os.getenv('GOOGLE_CLOUD_PROJECT')
dataset_id = os.getenv('BIGQUERY_DATASET')
table_id = f"{project_id}.{dataset_id}.product_taxonomy"

client = bigquery.Client(project=project_id)

# Pick a random product to test with
test_query = f"""
SELECT 
    product_id,
    taxonomy_description,
    taxonomy_embedding
FROM `{table_id}`
WHERE ARRAY_LENGTH(taxonomy_embedding) > 0
LIMIT 1
"""

print("=" * 80)
print("TESTING SEMANTIC SIMILARITY SEARCH")
print("=" * 80)

test_product = list(client.query(test_query).result())[0]
print(f"\nTest Product: {test_product.product_id}")
print(f"Description: {test_product.taxonomy_description}")

# Find similar products using cosine similarity
similarity_query = f"""
WITH test_product AS (
  SELECT taxonomy_embedding as test_embedding
  FROM `{table_id}`
  WHERE product_id = '{test_product.product_id}'
),
similarities AS (
  SELECT 
    p.product_id,
    p.taxonomy_description,
    p.garment_upper_body,
    p.garment_lower_body,
    p.colour,
    -- Cosine similarity calculation
    (
      SELECT SUM(a * b) 
      FROM UNNEST(p.taxonomy_embedding) a WITH OFFSET pos
      JOIN UNNEST(t.test_embedding) b WITH OFFSET pos2 
      ON pos = pos2
    ) / (
      SQRT((SELECT SUM(a * a) FROM UNNEST(p.taxonomy_embedding) a)) *
      SQRT((SELECT SUM(b * b) FROM UNNEST(t.test_embedding) b))
    ) as similarity_score
  FROM `{table_id}` p, test_product t
  WHERE p.product_id != '{test_product.product_id}'
  AND ARRAY_LENGTH(p.taxonomy_embedding) > 0
)
SELECT *
FROM similarities
ORDER BY similarity_score DESC
LIMIT 10
"""

print("\n" + "=" * 80)
print("TOP 10 MOST SIMILAR PRODUCTS (by embedding similarity)")
print("=" * 80)

results = client.query(similarity_query).result()

for idx, row in enumerate(results, 1):
    print(f"\n{idx}. {row.product_id} (Similarity: {row.similarity_score:.4f})")
    print(f"   Garment: {row.garment_upper_body or ''} {row.garment_lower_body or ''}")
    print(f"   Color: {row.colour}")
    print(f"   Description: {row.taxonomy_description[:100]}...")

print("\n✓ Semantic similarity search is working!")

