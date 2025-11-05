"""
Update existing taxonomy records with descriptions and embeddings.
This script processes products that already have taxonomy extracted but are missing
the taxonomy_description and taxonomy_embedding fields.
"""
import os
from datetime import datetime, timezone
from google.cloud import bigquery
import vertexai
from vertexai.language_models import TextEmbeddingModel
from dotenv import load_dotenv
import time

# Load environment variables
load_dotenv()

project_id = os.getenv('GOOGLE_CLOUD_PROJECT')
region = os.getenv('GOOGLE_CLOUD_REGION')
dataset_id = os.getenv('BIGQUERY_DATASET')

# Initialize clients
bq_client = bigquery.Client(project=project_id)
vertexai.init(project=project_id, location=region)
embedding_model = TextEmbeddingModel.from_pretrained("text-embedding-004")

def generate_taxonomy_description(row):
    """Generate a natural language description from taxonomy attributes."""
    parts = []
    
    # Garment type
    if row.garment_upper_body:
        parts.append(row.garment_upper_body)
    if row.garment_lower_body:
        parts.append(row.garment_lower_body)
    if row.garment_full_body:
        parts.append(row.garment_full_body)
    if row.shoes:
        parts.append(row.shoes)
    
    # Style and fit
    if row.style:
        parts.append(f"style: {row.style}")
    if row.fit:
        parts.append(f"fit: {row.fit}")
    if row.shape:
        parts.append(f"shape: {row.shape}")
    
    # Lengths
    if row.garment_length:
        parts.append(f"{row.garment_length} length")
    if row.sleeve_length:
        parts.append(f"{row.sleeve_length}")
    
    # Details
    if row.front_closure:
        parts.append(f"closure: {row.front_closure}")
    if row.collar_style:
        parts.append(f"collar: {row.collar_style}")
    if row.neckline_style:
        parts.append(f"neckline: {row.neckline_style}")
    if row.detail:
        parts.append(f"detail: {row.detail}")
    
    # Materials
    materials = []
    if row.key_material_textile_jersey:
        materials.append(row.key_material_textile_jersey)
    if row.key_material_textile_knitted:
        materials.append(row.key_material_textile_knitted)
    if row.key_material_textile_woven:
        materials.append(row.key_material_textile_woven)
    if row.key_material_leather:
        materials.append(row.key_material_leather)
    if materials:
        parts.append(f"material: {', '.join(materials)}")
    
    # Patterns
    if row.all_over_pattern:
        parts.append(f"pattern: {row.all_over_pattern}")
    if row.placement_graphics:
        parts.append(f"graphics: {row.placement_graphics}")
    
    # Color
    if row.colour:
        color_desc = row.colour
        if row.colour_values:
            color_desc = f"{row.colour_values} {color_desc}"
        parts.append(f"color: {color_desc}")
    
    if not parts:
        return None
    
    description = "Fashion product: " + ", ".join(parts)
    return description

def generate_embedding(text):
    """Generate embedding vector from text."""
    if not text:
        return None
    
    try:
        embeddings = embedding_model.get_embeddings([text])
        if embeddings and len(embeddings) > 0:
            return embeddings[0].values
        return None
    except Exception as e:
        print(f"  Warning: Failed to generate embedding: {e}")
        return None

def update_products(limit=None):
    """Update existing products with descriptions and embeddings."""
    
    table_id = f"{project_id}.{dataset_id}.product_taxonomy"
    
    # Find products that need updating (have taxonomy but no embedding)
    query = f"""
    SELECT 
        product_id,
        garment_lower_body,
        garment_upper_body,
        garment_full_body,
        shoes,
        style,
        fit,
        shape,
        garment_length,
        sleeve_length,
        front_closure,
        collar_style,
        neckline_style,
        waist_rise,
        waistband_solution,
        detail,
        heel_type_shoes,
        toe_shape_shoes,
        all_over_pattern,
        placement_graphics,
        key_material_textile_jersey,
        key_material_textile_knitted,
        key_material_textile_woven,
        key_material_leather,
        colour,
        colour_values
    FROM `{table_id}`
    WHERE extraction_status = 'SUCCESS'
    AND (taxonomy_description IS NULL OR ARRAY_LENGTH(taxonomy_embedding) = 0)
    ORDER BY product_id
    """
    
    if limit:
        query += f" LIMIT {limit}"
    
    print(f"Querying products that need embedding updates...")
    results = bq_client.query(query).result()
    
    products = list(results)
    print(f"Found {len(products)} products to update\n")
    
    if not products:
        print("No products need updating!")
        return
    
    # Process each product
    updated_count = 0
    
    for idx, row in enumerate(products, 1):
        print(f"[{idx}/{len(products)}] Updating {row.product_id}...")
        
        # Generate description
        description = generate_taxonomy_description(row)
        
        if not description:
            print(f"  ⚠ No taxonomy data to generate description")
            continue
        
        print(f"  ✓ Description: {description[:80]}...")
        
        # Generate embedding
        embedding = generate_embedding(description)
        
        if not embedding:
            print(f"  ⚠ Failed to generate embedding")
            continue
        
        print(f"  ✓ Generated embedding (dim: {len(embedding)})")
        
        # Use MERGE instead of UPDATE to work with streaming buffer
        # Create a temporary table with the update
        temp_table_id = f"{project_id}.{dataset_id}.temp_embedding_updates"
        
        # First, create or replace temp table
        temp_data = [{
            'product_id': row.product_id,
            'taxonomy_description': description,
            'taxonomy_embedding': embedding
        }]
        
        try:
            from google.cloud.bigquery import LoadJobConfig, WriteDisposition
            
            job_config = LoadJobConfig(
                write_disposition=WriteDisposition.WRITE_TRUNCATE,
                autodetect=False,
                schema=[
                    bigquery.SchemaField("product_id", "STRING"),
                    bigquery.SchemaField("taxonomy_description", "STRING"),
                    bigquery.SchemaField("taxonomy_embedding", "FLOAT64", mode="REPEATED"),
                ]
            )
            
            load_job = bq_client.load_table_from_json(
                temp_data, 
                temp_table_id,
                job_config=job_config
            )
            load_job.result()
            
            # Now merge it
            merge_query = f"""
            MERGE `{table_id}` T
            USING `{temp_table_id}` S
            ON T.product_id = S.product_id
            WHEN MATCHED THEN
              UPDATE SET 
                taxonomy_description = S.taxonomy_description,
                taxonomy_embedding = S.taxonomy_embedding
            """
            
            merge_job = bq_client.query(merge_query)
            merge_job.result()
            
            print(f"  ✓ Updated in BigQuery via MERGE")
            updated_count += 1
        except Exception as e:
            print(f"  ✗ Error updating: {e}")
        
        # Small delay to avoid rate limits
        time.sleep(0.5)
    
    print(f"\n✓ Updated {updated_count} products with descriptions and embeddings")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Update existing products with embeddings')
    parser.add_argument('--limit', type=int, default=None, help='Limit number of products to update')
    parser.add_argument('--all', action='store_true', help='Update all products')
    
    args = parser.parse_args()
    
    limit = None if args.all else (args.limit or 10)
    
    print("=" * 80)
    print("UPDATE EXISTING PRODUCTS WITH EMBEDDINGS")
    print("=" * 80)
    print(f"Project: {project_id}")
    print(f"Limit: {limit if limit else 'All'}")
    print("=" * 80 + "\n")
    
    update_products(limit=limit)

