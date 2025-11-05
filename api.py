"""
Flask API for Assortment Gap Analysis.
Provides endpoints for:
- Uploading and analyzing new product images
- Searching for similar products in the assortment
- Gap analysis
"""
import os
import json
import tempfile
from datetime import datetime, timezone
from flask import Flask, request, jsonify
from flask_cors import CORS
from google.cloud import bigquery
from google.cloud import storage
import vertexai
from vertexai.generative_models import GenerativeModel, Part
from dotenv import load_dotenv
import pandas as pd

# Load environment variables
load_dotenv()

app = Flask(__name__, static_folder='static', static_url_path='')
CORS(app)  # Enable CORS for frontend

# Register blueprints
from search import search_bp
app.register_blueprint(search_bp)

# Configuration
project_id = os.getenv('GOOGLE_CLOUD_PROJECT')
region = os.getenv('GOOGLE_CLOUD_REGION')
dataset_id = os.getenv('BIGQUERY_DATASET')
gemini_model_name = os.getenv('GEMINI_IMAGE_MODEL', 'gemini-2.0-flash-exp')

# Initialize clients
bq_client = bigquery.Client(project=project_id)
storage_client = storage.Client(project=project_id)
vertexai.init(project=project_id, location=region)

# Load taxonomy reference
taxonomy_df = pd.read_csv("Taxonomy Excel(Taxonomy Clothing & Shoes).csv", encoding='latin-1')

def build_taxonomy_prompt():
    """Build prompt for Gemini (same as in extract_taxonomy.py)."""
    taxonomy_columns = taxonomy_df.columns.tolist()
    taxonomy_values = {}
    
    for col in taxonomy_columns:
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
            values = taxonomy_values[display_name][:30]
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

def extract_taxonomy_from_image_bytes(image_bytes):
    """Extract taxonomy from image bytes using Gemini."""
    try:
        model = GenerativeModel(gemini_model_name)
        prompt = build_taxonomy_prompt()
        
        # Create temporary GCS upload
        bucket_name = "assortment_automation"
        temp_filename = f"temp_uploads/{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f')}.jpg"
        
        bucket = storage_client.bucket(bucket_name)
        blob = bucket.blob(temp_filename)
        blob.upload_from_string(image_bytes, content_type='image/jpeg')
        
        gcs_uri = f"gs://{bucket_name}/{temp_filename}"
        
        # Extract taxonomy
        image_part = Part.from_uri(gcs_uri, mime_type="image/jpeg")
        response = model.generate_content([prompt, image_part])
        
        response_text = response.text.strip()
        
        # Clean up response
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()
        
        taxonomy_data = json.loads(response_text)
        
        # Clean up temporary file
        blob.delete()
        
        return taxonomy_data, None, gcs_uri
    
    except Exception as e:
        return None, str(e), None

def convert_gcs_uri_to_url(gcs_uri):
    """Convert gs://bucket/path to /api/image/bucket/path"""
    if not gcs_uri or not gcs_uri.startswith('gs://'):
        return None
    # Remove gs:// prefix
    path = gcs_uri[5:]  # Remove 'gs://'
    return f'/api/image/{path}'

def find_similar_products(taxonomy_data, query_embedding, limit=20):
    """Find similar products using embedding-based semantic similarity."""
    
    table_id = f"{project_id}.{dataset_id}.product_taxonomy"
    
    if not query_embedding or len(query_embedding) == 0:
        # Fallback: attribute matching if no embedding
        return find_similar_products_by_attributes(taxonomy_data, limit)
    
    # Use embedding-based cosine similarity
    query = f"""
    WITH query_embedding AS (
      SELECT {query_embedding} as embedding
    ),
    similarities AS (
      SELECT 
        p.product_id,
        p.image_filename,
        p.gcs_uri,
        p.garment_upper_body,
        p.garment_lower_body,
        p.garment_full_body,
        p.shoes,
        p.style,
        p.fit,
        p.shape,
        p.garment_length,
        p.sleeve_length,
        p.front_closure,
        p.collar_style,
        p.neckline_style,
        p.waist_rise,
        p.waistband_solution,
        p.detail,
        p.heel_type_shoes,
        p.toe_shape_shoes,
        p.all_over_pattern,
        p.placement_graphics,
        p.key_material_textile_jersey,
        p.key_material_textile_knitted,
        p.key_material_textile_woven,
        p.key_material_leather,
        p.colour,
        p.colour_values,
        p.taxonomy_description,
        -- Cosine similarity calculation
        (
          SELECT SUM(a * b) 
          FROM UNNEST(p.taxonomy_embedding) a WITH OFFSET pos
          JOIN UNNEST(q.embedding) b WITH OFFSET pos2 
          ON pos = pos2
        ) / (
          SQRT((SELECT SUM(a * a) FROM UNNEST(p.taxonomy_embedding) a)) *
          SQRT((SELECT SUM(b * b) FROM UNNEST(q.embedding) b))
        ) as similarity_score
      FROM `{table_id}` p, query_embedding q
      WHERE p.extraction_status = 'SUCCESS'
      AND ARRAY_LENGTH(p.taxonomy_embedding) > 0
    )
    SELECT *
    FROM similarities
    WHERE similarity_score IS NOT NULL
    ORDER BY similarity_score DESC
    LIMIT {limit}
    """
    
    try:
        results = bq_client.query(query).result()
        
        products = []
        for row in results:
            product = {
                'product_id': row.product_id,
                'image_filename': row.image_filename,
                'gcs_uri': row.gcs_uri,
                'image_url': convert_gcs_uri_to_url(row.gcs_uri),  # Add proxy URL
                'similarity_score': round(float(row.similarity_score), 4),
                'taxonomy': {
                    'garment_upper_body': row.garment_upper_body,
                    'garment_lower_body': row.garment_lower_body,
                    'garment_full_body': row.garment_full_body,
                    'shoes': row.shoes,
                    'style': row.style,
                    'fit': row.fit,
                    'shape': row.shape,
                    'garment_length': row.garment_length,
                    'sleeve_length': row.sleeve_length,
                    'front_closure': row.front_closure,
                    'collar_style': row.collar_style,
                    'neckline_style': row.neckline_style,
                    'waist_rise': row.waist_rise,
                    'waistband_solution': row.waistband_solution,
                    'detail': row.detail,
                    'heel_type_shoes': row.heel_type_shoes,
                    'toe_shape_shoes': row.toe_shape_shoes,
                    'all_over_pattern': row.all_over_pattern,
                    'placement_graphics': row.placement_graphics,
                    'key_material_textile_jersey': row.key_material_textile_jersey,
                    'key_material_textile_knitted': row.key_material_textile_knitted,
                    'key_material_textile_woven': row.key_material_textile_woven,
                    'key_material_leather': row.key_material_leather,
                    'colour': row.colour,
                    'colour_values': row.colour_values,
                },
                'description': row.taxonomy_description
            }
            
            products.append(product)
        
        return products
    
    except Exception as e:
        print(f"Error finding similar products by embedding: {e}")
        # Fallback to attribute matching
        return find_similar_products_by_attributes(taxonomy_data, limit)

def find_similar_products_by_attributes(taxonomy_data, limit=20):
    """Fallback: Find similar products based on attribute matching."""
    
    table_id = f"{project_id}.{dataset_id}.product_taxonomy"
    
    where_clauses = []
    for key, value in taxonomy_data.items():
        if value and value != "null":
            escaped_value = str(value).replace("'", "''")
            where_clauses.append(f"{key} = '{escaped_value}'")
    
    if not where_clauses:
        match_conditions = "1"
    else:
        match_conditions = " + ".join([f"IF({clause}, 1, 0)" for clause in where_clauses])
    
    query = f"""
    SELECT 
        product_id,
        image_filename,
        gcs_uri,
        garment_upper_body,
        garment_lower_body,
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
        colour_values,
        taxonomy_description,
        ({match_conditions}) as match_score
    FROM `{table_id}`
    WHERE extraction_status = 'SUCCESS'
    ORDER BY match_score DESC, product_id
    LIMIT {limit}
    """
    
    try:
        results = bq_client.query(query).result()
        
        products = []
        for row in results:
            product = {
                'product_id': row.product_id,
                'image_filename': row.image_filename,
                'gcs_uri': row.gcs_uri,
                'image_url': convert_gcs_uri_to_url(row.gcs_uri),  # Add proxy URL
                'match_score': int(row.match_score) if hasattr(row, 'match_score') else 0,
                'taxonomy': {
                    'garment_upper_body': row.garment_upper_body,
                    'garment_lower_body': row.garment_lower_body,
                    'garment_full_body': row.garment_full_body,
                    'shoes': row.shoes,
                    'style': row.style,
                    'fit': row.fit,
                    'shape': row.shape,
                    'garment_length': row.garment_length,
                    'sleeve_length': row.sleeve_length,
                    'front_closure': row.front_closure,
                    'collar_style': row.collar_style,
                    'neckline_style': row.neckline_style,
                    'waist_rise': row.waist_rise,
                    'waistband_solution': row.waistband_solution,
                    'detail': row.detail,
                    'heel_type_shoes': row.heel_type_shoes,
                    'toe_shape_shoes': row.toe_shape_shoes,
                    'all_over_pattern': row.all_over_pattern,
                    'placement_graphics': row.placement_graphics,
                    'key_material_textile_jersey': row.key_material_textile_jersey,
                    'key_material_textile_knitted': row.key_material_textile_knitted,
                    'key_material_textile_woven': row.key_material_textile_woven,
                    'key_material_leather': row.key_material_leather,
                    'colour': row.colour,
                    'colour_values': row.colour_values,
                },
                'description': row.taxonomy_description
            }
            
            products.append(product)
        
        return products
    
    except Exception as e:
        print(f"Error finding similar products: {e}")
        return []

@app.route('/')
def index():
    """Serve the main application page."""
    return app.send_static_file('index.html')

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({'status': 'healthy', 'service': 'Assortment Gap Analysis API'})

@app.route('/api/image/<path:gcs_path>', methods=['GET'])
def proxy_image(gcs_path):
    """Proxy GCS images to the frontend."""
    try:
        # Parse GCS URI - expecting format: bucket/path/to/image.jpg
        parts = gcs_path.split('/', 1)
        if len(parts) != 2:
            return jsonify({'error': 'Invalid GCS path'}), 400
        
        bucket_name, blob_path = parts
        
        # Get the blob from GCS
        bucket = storage_client.bucket(bucket_name)
        blob = bucket.blob(blob_path)
        
        if not blob.exists():
            return jsonify({'error': 'Image not found'}), 404
        
        # Download image
        image_bytes = blob.download_as_bytes()
        
        # Determine content type
        content_type = 'image/jpeg'
        if blob_path.endswith('.png'):
            content_type = 'image/png'
        elif blob_path.endswith('.gif'):
            content_type = 'image/gif'
        elif blob_path.endswith('.webp'):
            content_type = 'image/webp'
        
        # Return image with appropriate headers
        from flask import Response
        return Response(image_bytes, mimetype=content_type, headers={
            'Cache-Control': 'public, max-age=86400'  # Cache for 24 hours
        })
    
    except Exception as e:
        print(f"Error proxying image: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/analyze', methods=['POST'])
def analyze_image():
    """Analyze uploaded image and find similar products."""
    
    if 'image' not in request.files:
        return jsonify({'error': 'No image file provided'}), 400
    
    image_file = request.files['image']
    
    if image_file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    try:
        # Read image bytes
        image_bytes = image_file.read()
        
        # Extract taxonomy
        taxonomy_data, error, gcs_uri = extract_taxonomy_from_image_bytes(image_bytes)
        
        if error:
            return jsonify({'error': f'Failed to extract taxonomy: {error}'}), 500
        
        # Generate description and embedding from taxonomy for query
        from extract_taxonomy import generate_taxonomy_description, generate_embedding
        query_description = generate_taxonomy_description(taxonomy_data)
        query_embedding = generate_embedding(query_description) if query_description else None
        
        # Find similar products using embedding-based search
        similar_products = find_similar_products(taxonomy_data, query_embedding, limit=20)
        
        # Gap analysis - identify missing attributes in assortment
        gaps = analyze_gaps(taxonomy_data, similar_products)
        
        return jsonify({
            'success': True,
            'uploaded_image_taxonomy': taxonomy_data,
            'similar_products': similar_products,
            'gap_analysis': gaps,
            'temp_gcs_uri': gcs_uri
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/products', methods=['GET'])
def get_products():
    """Get all products with taxonomy."""
    
    limit = request.args.get('limit', 50, type=int)
    offset = request.args.get('offset', 0, type=int)
    
    table_id = f"{project_id}.{dataset_id}.product_taxonomy"
    
    query = f"""
    SELECT 
        product_id,
        image_filename,
        gcs_uri,
        garment_upper_body,
        garment_lower_body,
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
    ORDER BY product_id
    LIMIT {limit}
    OFFSET {offset}
    """
    
    try:
        results = bq_client.query(query).result()
        
        products = []
        for row in results:
            products.append({
                'product_id': row.product_id,
                'image_filename': row.image_filename,
                'gcs_uri': row.gcs_uri,
                'image_url': convert_gcs_uri_to_url(row.gcs_uri),  # Add proxy URL
                'taxonomy': {
                    'garment_upper_body': row.garment_upper_body,
                    'garment_lower_body': row.garment_lower_body,
                    'garment_full_body': row.garment_full_body,
                    'shoes': row.shoes,
                    'style': row.style,
                    'fit': row.fit,
                    'shape': row.shape,
                    'garment_length': row.garment_length,
                    'sleeve_length': row.sleeve_length,
                    'front_closure': row.front_closure,
                    'collar_style': row.collar_style,
                    'neckline_style': row.neckline_style,
                    'waist_rise': row.waist_rise,
                    'waistband_solution': row.waistband_solution,
                    'detail': row.detail,
                    'heel_type_shoes': row.heel_type_shoes,
                    'toe_shape_shoes': row.toe_shape_shoes,
                    'all_over_pattern': row.all_over_pattern,
                    'placement_graphics': row.placement_graphics,
                    'key_material_textile_jersey': row.key_material_textile_jersey,
                    'key_material_textile_knitted': row.key_material_textile_knitted,
                    'key_material_textile_woven': row.key_material_textile_woven,
                    'key_material_leather': row.key_material_leather,
                    'colour': row.colour,
                    'colour_values': row.colour_values,
                }
            })
        
        return jsonify({
            'success': True,
            'products': products,
            'count': len(products)
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def analyze_gaps(new_product_taxonomy, similar_products):
    """
    Analyze gaps between new product and existing assortment.
    
    NEW APPROACH:
    - Coverage score is the AVERAGE percentage of how well each attribute is represented
    - Not just "exists" vs "doesn't exist" - considers HOW MANY products have it
    - More granular gap categories: Critical (0%), Very Rare (<5%), Rare (5-20%), Underrepresented (20-50%)
    - BEST MATCH ANALYSIS: Find the single product that matches the most attributes
    """
    
    gaps = {
        'critical_gaps': [],        # 0% - Not in any product
        'very_rare_attributes': [], # <5% - In less than 1 out of 20 products
        'rare_attributes': [],      # 5-20% - Underrepresented
        'underrepresented': [],     # 20-50% - Moderate representation
        'well_represented': [],     # 50%+ - Good coverage
        'coverage_score': 0,
        'weighted_coverage_score': 0,
        'attribute_details': [],
        'best_match_product': None,  # NEW: The single best matching product
        'best_match_coverage': 0,    # NEW: % of attributes covered by best match
        'coverage_concentration': 'dispersed'  # NEW: concentrated vs dispersed
    }
    
    if not similar_products:
        return gaps
    
    total_similar = len(similar_products)
    attribute_percentages = []
    
    # Get all non-null attributes from uploaded product
    uploaded_attributes = {k: v for k, v in new_product_taxonomy.items() if v and v != "null"}
    total_uploaded_attributes = len(uploaded_attributes)
    
    # Analyze each attribute in the uploaded product
    for key, value in uploaded_attributes.items():
        # Count how many similar products have this EXACT attribute value
        matches = sum(1 for p in similar_products 
                     if p['taxonomy'].get(key) == value)
        
        match_percentage = (matches / total_similar * 100) if total_similar > 0 else 0
        
        # Store for coverage calculation
        attribute_percentages.append(match_percentage)
        
        # Create detailed attribute info
        attr_info = {
            'attribute': key,
            'value': value,
            'match_count': matches,
            'total_products': total_similar,
            'match_percentage': round(match_percentage, 1),
            'representation_level': get_representation_level(match_percentage)
        }
        
        # Categorize by severity
        if match_percentage == 0:
            gaps['critical_gaps'].append(attr_info)
        elif match_percentage < 5:
            gaps['very_rare_attributes'].append(attr_info)
        elif match_percentage < 20:
            gaps['rare_attributes'].append(attr_info)
        elif match_percentage < 50:
            gaps['underrepresented'].append(attr_info)
        else:
            gaps['well_represented'].append(attr_info)
        
        gaps['attribute_details'].append(attr_info)
    
    # Calculate coverage scores
    if attribute_percentages:
        # Average Coverage Score: Average of all attribute percentages
        gaps['coverage_score'] = round(sum(attribute_percentages) / len(attribute_percentages), 1)
        
        # Weighted Coverage Score: Penalizes low percentages more heavily
        weighted_percentages = [p ** 0.7 for p in attribute_percentages]
        gaps['weighted_coverage_score'] = round(sum(weighted_percentages) / len(weighted_percentages), 1)
    
    # NEW: Find the BEST MATCH product (single product with most attribute matches)
    best_match = None
    best_match_count = 0
    best_match_coverage_pct = 0
    
    for product in similar_products:
        # Count how many attributes this specific product matches
        matches = sum(
            1 for key, value in uploaded_attributes.items()
            if product['taxonomy'].get(key) == value
        )
        
        if matches > best_match_count:
            best_match_count = matches
            best_match = product
            best_match_coverage_pct = (matches / total_uploaded_attributes * 100) if total_uploaded_attributes > 0 else 0
    
    if best_match:
        gaps['best_match_product'] = {
            'product_id': best_match.get('product_id'),
            'matched_attributes': best_match_count,
            'total_attributes': total_uploaded_attributes,
            'coverage_percentage': round(best_match_coverage_pct, 1),
            'similarity_score': round(best_match.get('similarity_score', 0) * 100, 1) if best_match.get('similarity_score') else None,
            'image_url': best_match.get('image_url'),
            'gcs_uri': best_match.get('gcs_uri')
        }
        gaps['best_match_coverage'] = round(best_match_coverage_pct, 1)
        
        # Determine if coverage is CONCENTRATED (one product has it) or DISPERSED (scattered)
        if best_match_coverage_pct >= 70:
            gaps['coverage_concentration'] = 'highly_concentrated'
        elif best_match_coverage_pct >= 50:
            gaps['coverage_concentration'] = 'concentrated'
        elif best_match_coverage_pct >= 30:
            gaps['coverage_concentration'] = 'moderate'
        else:
            gaps['coverage_concentration'] = 'dispersed'
    
    return gaps

def get_representation_level(percentage):
    """Get human-readable representation level."""
    if percentage == 0:
        return "Critical Gap"
    elif percentage < 5:
        return "Very Rare"
    elif percentage < 20:
        return "Rare"
    elif percentage < 50:
        return "Underrepresented"
    else:
        return "Well Represented"

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)

