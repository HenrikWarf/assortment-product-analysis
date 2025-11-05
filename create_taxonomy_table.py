"""
Create BigQuery table for storing extracted taxonomy data.
"""
import os
from google.cloud import bigquery
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

project_id = os.getenv('GOOGLE_CLOUD_PROJECT')
dataset_id = os.getenv('BIGQUERY_DATASET')

client = bigquery.Client(project=project_id)

# Define the new table for taxonomy data
table_id = f"{project_id}.{dataset_id}.product_taxonomy"

# Read taxonomy CSV to understand all possible values
import pandas as pd

taxonomy_df = pd.read_csv("Taxonomy Excel(Taxonomy Clothing & Shoes).csv", encoding='latin-1')
print("Taxonomy columns:", taxonomy_df.columns.tolist())
print(f"Total taxonomy rows: {len(taxonomy_df)}")

# Define schema for the taxonomy table
schema = [
    bigquery.SchemaField("product_id", "STRING", mode="REQUIRED", description="Original product ID"),
    bigquery.SchemaField("image_filename", "STRING", mode="REQUIRED", description="Image filename"),
    bigquery.SchemaField("gcs_uri", "STRING", mode="REQUIRED", description="GCS URI of the image"),
    
    # Taxonomy fields from CSV
    bigquery.SchemaField("garment_lower_body", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("garment_upper_body", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("garment_full_body", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("shoes", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("style", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("fit", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("shape", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("garment_length", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("sleeve_length", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("front_closure", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("collar_style", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("neckline_style", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("waist_rise", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("waistband_solution", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("detail", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("heel_type_shoes", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("toe_shape_shoes", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("all_over_pattern", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("placement_graphics", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("key_material_textile_jersey", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("key_material_textile_knitted", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("key_material_textile_woven", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("key_material_leather", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("colour", "STRING", mode="NULLABLE"),
    bigquery.SchemaField("colour_values", "STRING", mode="NULLABLE"),
    
    # Metadata
    bigquery.SchemaField("extraction_timestamp", "TIMESTAMP", mode="REQUIRED", description="When taxonomy was extracted"),
    bigquery.SchemaField("gemini_model", "STRING", mode="REQUIRED", description="Gemini model used for extraction"),
    bigquery.SchemaField("extraction_status", "STRING", mode="REQUIRED", description="SUCCESS or ERROR"),
    bigquery.SchemaField("error_message", "STRING", mode="NULLABLE", description="Error message if extraction failed"),
    
    # Taxonomy-based description and embedding
    bigquery.SchemaField("taxonomy_description", "STRING", mode="NULLABLE", description="Text description generated from taxonomy values"),
    bigquery.SchemaField("taxonomy_embedding", "FLOAT64", mode="REPEATED", description="Embedding vector from taxonomy description"),
]

# Create the table
table = bigquery.Table(table_id, schema=schema)
table.description = "Product taxonomy extracted from images using Gemini AI"

try:
    table = client.create_table(table)
    print(f"✓ Created table {table_id}")
    print(f"  Total fields: {len(schema)}")
    print("\nTable Schema:")
    for field in schema:
        print(f"  - {field.name:40s} {field.field_type:10s} ({field.mode})")
except Exception as e:
    if "Already Exists" in str(e):
        print(f"Table {table_id} already exists. Skipping creation.")
    else:
        print(f"Error creating table: {e}")
        raise

