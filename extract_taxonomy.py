"""
Main script to extract taxonomy from product images using Gemini AI.
This script:
1. Loads products from BigQuery
2. Downloads images from GCS
3. Uses Gemini to extract taxonomy attributes
4. Stores results in product_taxonomy table
"""
import os
import json
from datetime import datetime, timezone
from google.cloud import bigquery
from google.cloud import storage
import vertexai
from vertexai.generative_models import GenerativeModel, Part
from vertexai.language_models import TextEmbeddingModel
from dotenv import load_dotenv
import pandas as pd
import time

# Load environment variables
load_dotenv()

project_id = os.getenv('GOOGLE_CLOUD_PROJECT')
region = os.getenv('GOOGLE_CLOUD_REGION')
dataset_id = os.getenv('BIGQUERY_DATASET')
table_id = os.getenv('BIGQUERY_TABLE')
gemini_model_name = os.getenv('GEMINI_IMAGE_MODEL', 'gemini-2.0-flash-exp')

# Initialize clients
bq_client = bigquery.Client(project=project_id)
storage_client = storage.Client(project=project_id)
vertexai.init(project=project_id, location=region)

# Initialize embedding model
embedding_model = TextEmbeddingModel.from_pretrained("text-embedding-004")

# Load taxonomy reference
taxonomy_df = pd.read_csv("Taxonomy Excel(Taxonomy Clothing & Shoes).csv", encoding='latin-1')

# Build taxonomy prompt from CSV columns
taxonomy_columns = taxonomy_df.columns.tolist()

def build_taxonomy_prompt():
    """Build a detailed prompt for Gemini based on taxonomy structure."""
    
    # Get all possible values for each taxonomy column
    taxonomy_values = {}
    for col in taxonomy_columns:
        # Get unique non-null values, remove empty strings
        values = taxonomy_df[col].dropna().unique().tolist()
        values = [str(v).strip() for v in values if str(v).strip() and str(v).lower() != 'nan']
        if values:
            taxonomy_values[col] = values
    
    prompt = """You are a fashion product taxonomy expert. Analyze this fashion product image and extract the following attributes.

IMPORTANT INSTRUCTIONS:
1. Return your response as a valid JSON object with the exact field names specified below.
2. For each attribute, select the MOST APPROPRIATE value from the provided options.
3. If an attribute is not applicable or visible in the image, use null.
4. Only use values from the provided options - do not invent new values.
5. Be as specific and accurate as possible based on what you can see in the image.

TAXONOMY ATTRIBUTES TO EXTRACT:

"""
    
    # Add each taxonomy category with its possible values
    field_mappings = {
        'Garment Lower body': 'garment_lower_body',
        'Garment Upper body': 'garment_upper_body',
        'Garment Full body': 'garment_full_body',
        'Shoes': 'shoes',
        'Style': 'style',
        'Fit': 'fit',
        'Shape': 'shape',
        'Garment length': 'garment_length',
        'Sleeve length': 'sleeve_length',
        'Front Closure': 'front_closure',
        'Collar Style': 'collar_style',
        'Neckline Style': 'neckline_style',
        'Waist rise': 'waist_rise',
        'Waistband solution': 'waistband_solution',
        'Detail': 'detail',
        'Heel type (shoes)': 'heel_type_shoes',
        'Toe Shape (Shoes)': 'toe_shape_shoes',
        'All-over pattern': 'all_over_pattern',
        'Placement Graphics': 'placement_graphics',
        'Key Material - Textile - Jersey': 'key_material_textile_jersey',
        'Key Material - Textile - Knitted': 'key_material_textile_knitted',
        'Key Material - Textile - Woven': 'key_material_textile_woven',
        'Key Material - Leather': 'key_material_leather',
        'Colour': 'colour',
        'Colour values': 'colour_values',
    }
    
    for display_name, field_name in field_mappings.items():
        if display_name in taxonomy_values and taxonomy_values[display_name]:
            values = taxonomy_values[display_name][:30]  # Limit to first 30 values for prompt length
            prompt += f"\n{field_name}:\n  Options: {', '.join(values)}\n"
    
    prompt += """
OUTPUT FORMAT:
Return a JSON object with these exact field names. Example:
{
  "garment_lower_body": "Jeans",
  "garment_upper_body": null,
  "garment_full_body": null,
  "shoes": null,
  "style": "5-pocket",
  "fit": "Slim fit",
  "shape": null,
  "garment_length": "Long",
  "sleeve_length": null,
  "front_closure": "Button fly",
  "collar_style": null,
  "neckline_style": null,
  "waist_rise": "Regular waist",
  "waistband_solution": "No waistband solution",
  "detail": "No detail",
  "heel_type_shoes": null,
  "toe_shape_shoes": null,
  "all_over_pattern": null,
  "placement_graphics": null,
  "key_material_textile_jersey": null,
  "key_material_textile_knitted": null,
  "key_material_textile_woven": "Denim",
  "key_material_leather": null,
  "colour": "Blue",
  "colour_values": "Dark"
}

Now analyze the image and return the JSON:
"""
    
    return prompt

def generate_taxonomy_description(taxonomy_data):
    """Generate a detailed, natural language description from taxonomy attributes."""
    if not taxonomy_data:
        return None
    
    description_parts = []
    
    # 1. Main Product Type & Category
    garment_types = []
    if taxonomy_data.get('garment_upper_body'):
        garment_types.append(f"a {taxonomy_data['garment_upper_body'].lower()}")
    if taxonomy_data.get('garment_lower_body'):
        garment_types.append(f"a pair of {taxonomy_data['garment_lower_body'].lower()}")
    if taxonomy_data.get('garment_full_body'):
        garment_types.append(f"a {taxonomy_data['garment_full_body'].lower()}")
    if taxonomy_data.get('shoes'):
        garment_types.append(f"a pair of {taxonomy_data['shoes'].lower()}")
    
    if garment_types:
        intro = f"This is {' and '.join(garment_types)}"
        description_parts.append(intro)
    else:
        description_parts.append("This is a fashion garment")
    
    # 2. Style Details
    style_details = []
    if taxonomy_data.get('style'):
        style_details.append(f"featuring {taxonomy_data['style'].lower()} style")
    if taxonomy_data.get('fit'):
        style_details.append(f"designed with a {taxonomy_data['fit'].lower()}")
    if taxonomy_data.get('shape'):
        style_details.append(f"with a {taxonomy_data['shape'].lower()} shape")
    
    if style_details:
        description_parts.append(", ".join(style_details))
    
    # 3. Length & Sleeve Details
    length_details = []
    if taxonomy_data.get('garment_length'):
        length_details.append(f"{taxonomy_data['garment_length'].lower()} length")
    if taxonomy_data.get('sleeve_length'):
        length_details.append(f"{taxonomy_data['sleeve_length'].lower()}")
    
    if length_details:
        description_parts.append(f"The garment has {' and '.join(length_details)}")
    
    # 4. Construction Details (Collar, Neckline, Closure)
    construction_details = []
    if taxonomy_data.get('collar_style'):
        construction_details.append(f"a {taxonomy_data['collar_style'].lower()}")
    if taxonomy_data.get('neckline_style'):
        construction_details.append(f"a {taxonomy_data['neckline_style'].lower()}")
    if taxonomy_data.get('front_closure'):
        construction_details.append(f"{taxonomy_data['front_closure'].lower()}")
    
    if construction_details:
        description_parts.append(f"It features {', '.join(construction_details)}")
    
    # 5. Waist & Special Details
    special_details = []
    if taxonomy_data.get('waist_rise'):
        special_details.append(f"with a {taxonomy_data['waist_rise'].lower()}")
    if taxonomy_data.get('waistband_solution'):
        special_details.append(f"including {taxonomy_data['waistband_solution'].lower()}")
    if taxonomy_data.get('detail') and taxonomy_data['detail'].lower() != 'no detail':
        special_details.append(f"decorated with {taxonomy_data['detail'].lower()}")
    
    if special_details:
        description_parts.append(", ".join(special_details))
    
    # 6. Shoe-Specific Details
    shoe_details = []
    if taxonomy_data.get('heel_type_shoes'):
        shoe_details.append(f"with {taxonomy_data['heel_type_shoes'].lower()}")
    if taxonomy_data.get('toe_shape_shoes'):
        shoe_details.append(f"and {taxonomy_data['toe_shape_shoes'].lower()}")
    
    if shoe_details:
        description_parts.append(f"The footwear has {' '.join(shoe_details)}")
    
    # 7. Material Composition
    materials = []
    if taxonomy_data.get('key_material_textile_jersey'):
        materials.append(taxonomy_data['key_material_textile_jersey'].lower())
    if taxonomy_data.get('key_material_textile_knitted'):
        materials.append(taxonomy_data['key_material_textile_knitted'].lower())
    if taxonomy_data.get('key_material_textile_woven'):
        materials.append(taxonomy_data['key_material_textile_woven'].lower())
    if taxonomy_data.get('key_material_leather'):
        materials.append(taxonomy_data['key_material_leather'].lower())
    
    if materials:
        if len(materials) == 1:
            description_parts.append(f"The material is {materials[0]}")
        else:
            description_parts.append(f"The materials include {', '.join(materials[:-1])} and {materials[-1]}")
    
    # 8. Patterns & Graphics
    pattern_details = []
    if taxonomy_data.get('all_over_pattern'):
        pattern_details.append(f"an all-over {taxonomy_data['all_over_pattern'].lower()} pattern")
    if taxonomy_data.get('placement_graphics'):
        pattern_details.append(f"{taxonomy_data['placement_graphics'].lower()} placement graphics")
    
    if pattern_details:
        description_parts.append(f"The design includes {' and '.join(pattern_details)}")
    
    # 9. Color (Most Important - Always at the End)
    if taxonomy_data.get('colour'):
        color_desc = taxonomy_data['colour'].lower()
        if taxonomy_data.get('colour_values'):
            color_desc = f"{taxonomy_data['colour_values'].lower()} {color_desc}"
        description_parts.append(f"The color is {color_desc}")
    
    # Combine all parts into flowing text
    if len(description_parts) == 0:
        return None
    
    # Join with proper punctuation
    description = ". ".join(description_parts)
    if not description.endswith('.'):
        description += "."
    
    return description

def generate_embedding(text):
    """Generate embedding vector from text using Vertex AI."""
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

def extract_taxonomy_from_image(gcs_uri):
    """Extract taxonomy from a single image using Gemini."""
    try:
        # Load the Gemini model
        model = GenerativeModel(gemini_model_name)
        
        # Build prompt
        prompt = build_taxonomy_prompt()
        
        # Create image part from GCS URI
        image_part = Part.from_uri(gcs_uri, mime_type="image/jpeg")
        
        # Generate content
        response = model.generate_content([prompt, image_part])
        
        # Extract JSON from response
        response_text = response.text.strip()
        
        # Clean up response - sometimes it has markdown code blocks
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()
        
        # Parse JSON
        taxonomy_data = json.loads(response_text)
        
        return taxonomy_data, None
    
    except Exception as e:
        print(f"  Error extracting taxonomy: {e}")
        return None, str(e)

def process_products(limit=None, offset=0):
    """Process products and extract taxonomy."""
    
    # Query products that haven't been processed yet
    source_table = f"{project_id}.{dataset_id}.{table_id}"
    dest_table = f"{project_id}.{dataset_id}.product_taxonomy"
    
    # Check which products have already been processed WITH descriptions and embeddings
    check_query = f"""
    SELECT product_id 
    FROM `{dest_table}`
    WHERE extraction_status = 'SUCCESS'
    AND taxonomy_description IS NOT NULL
    AND ARRAY_LENGTH(taxonomy_embedding) > 0
    """
    
    try:
        processed_products = bq_client.query(check_query).result()
        processed_ids = {row.product_id for row in processed_products}
        print(f"Found {len(processed_ids)} fully processed products (with embeddings)")
    except Exception as e:
        print(f"No products fully processed yet: {e}")
        processed_ids = set()
    
    # Query products to process
    query = f"""
    SELECT 
        product_id,
        image_filename,
        gcs_uri
    FROM `{source_table}`
    ORDER BY product_id
    """
    
    if limit:
        query += f" LIMIT {limit}"
    if offset:
        query += f" OFFSET {offset}"
    
    print(f"\nQuerying products from {source_table}...")
    products = bq_client.query(query).result()
    
    # Convert to list to count
    products_list = list(products)
    total_products = len(products_list)
    print(f"Found {total_products} total products")
    
    # Filter out already processed
    products_to_process = [p for p in products_list if p.product_id not in processed_ids]
    print(f"Need to process {len(products_to_process)} products\n")
    
    if not products_to_process:
        print("No products to process!")
        return
    
    # Process each product
    results = []
    
    for idx, product in enumerate(products_to_process, 1):
        print(f"[{idx}/{len(products_to_process)}] Processing {product.product_id}...")
        print(f"  Image: {product.image_filename}")
        print(f"  GCS URI: {product.gcs_uri}")
        
        # Extract taxonomy
        taxonomy_data, error = extract_taxonomy_from_image(product.gcs_uri)
        
        # Prepare row for BigQuery
        row = {
            'product_id': product.product_id,
            'image_filename': product.image_filename,
            'gcs_uri': product.gcs_uri,
            'extraction_timestamp': datetime.now(timezone.utc).isoformat(),
            'gemini_model': gemini_model_name,
            'extraction_status': 'SUCCESS' if taxonomy_data else 'ERROR',
            'error_message': error
        }
        
        # Add taxonomy fields
        if taxonomy_data:
            for key, value in taxonomy_data.items():
                row[key] = value
            
            # Generate description and embedding from taxonomy
            description = generate_taxonomy_description(taxonomy_data)
            if description:
                row['taxonomy_description'] = description
                print(f"  ✓ Generated description: {description[:80]}...")
                
                # Generate embedding
                embedding = generate_embedding(description)
                if embedding:
                    row['taxonomy_embedding'] = embedding
                    print(f"  ✓ Generated embedding (dim: {len(embedding)})")
                else:
                    print(f"  ⚠ Failed to generate embedding")
            
            print(f"  ✓ Extracted taxonomy")
        else:
            print(f"  ✗ Failed to extract taxonomy")
        
        results.append(row)
        
        # Insert into BigQuery every 10 products
        if len(results) >= 10:
            insert_results(results, dest_table)
            results = []
        
        # Rate limiting - avoid hitting API limits
        time.sleep(2)
    
    # Insert any remaining results
    if results:
        insert_results(results, dest_table)
    
    print(f"\n✓ Completed processing {len(products_to_process)} products")

def insert_results(rows, table_id):
    """Insert results into BigQuery using load_table_from_json."""
    try:
        # Use load_table_from_json which doesn't cache schema
        from google.cloud.bigquery import LoadJobConfig, WriteDisposition
        
        job_config = LoadJobConfig(
            write_disposition=WriteDisposition.WRITE_APPEND,
            autodetect=False
        )
        
        job = bq_client.load_table_from_json(
            rows, 
            table_id,
            job_config=job_config
        )
        
        job.result()  # Wait for the job to complete
        
        if job.errors:
            print(f"  ⚠ Errors inserting rows: {job.errors}")
        else:
            print(f"  ✓ Inserted {len(rows)} rows into BigQuery")
    except Exception as e:
        print(f"  ✗ Error inserting into BigQuery: {e}")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Extract taxonomy from product images')
    parser.add_argument('--limit', type=int, default=None, help='Limit number of products to process')
    parser.add_argument('--offset', type=int, default=0, help='Offset for pagination')
    parser.add_argument('--test', action='store_true', help='Test with just 1 product')
    
    args = parser.parse_args()
    
    limit = 1 if args.test else args.limit
    
    print("=" * 80)
    print("FASHION PRODUCT TAXONOMY EXTRACTION")
    print("=" * 80)
    print(f"Project: {project_id}")
    print(f"Region: {region}")
    print(f"Model: {gemini_model_name}")
    print(f"Limit: {limit if limit else 'All'}")
    print(f"Offset: {args.offset}")
    print("=" * 80)
    
    process_products(limit=limit, offset=args.offset)

