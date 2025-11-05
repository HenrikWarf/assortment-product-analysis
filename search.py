"""
Search API Blueprint for text-based product search.
Converts natural language queries to embeddings and searches BigQuery.
"""
import os
from flask import Blueprint, request, jsonify
from google.cloud import bigquery
from vertexai.language_models import TextEmbeddingModel
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Create blueprint
search_bp = Blueprint('search', __name__)

# Configuration
project_id = os.getenv('GOOGLE_CLOUD_PROJECT')
dataset_id = os.getenv('BIGQUERY_DATASET')

# Initialize clients
bq_client = bigquery.Client(project=project_id)
embedding_model = TextEmbeddingModel.from_pretrained("text-embedding-004")

def convert_gcs_uri_to_url(gcs_uri):
    """Convert gs://bucket/path to /api/image/bucket/path"""
    if not gcs_uri or not gcs_uri.startswith('gs://'):
        return None
    path = gcs_uri[5:]  # Remove 'gs://'
    return f'/api/image/{path}'

def search_by_text(query_text, limit=20):
    """
    Search for similar products using text embedding.
    
    Args:
        query_text: Natural language search query
        limit: Maximum number of results to return
    
    Returns:
        List of product dictionaries with similarity scores
    """
    try:
        # Generate embedding from text
        embeddings = embedding_model.get_embeddings([query_text])
        if not embeddings or len(embeddings) == 0:
            return []
        
        query_embedding = embeddings[0].values
        
        # Convert embedding to BigQuery format
        embedding_str = str(list(query_embedding))
        
        # Build BigQuery query with cosine similarity
        table_id = f"{project_id}.{dataset_id}.product_taxonomy"
        
        query = f"""
        WITH query_embedding AS (
          SELECT {embedding_str} as embedding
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
        
        # Execute query
        query_job = bq_client.query(query)
        results = query_job.result()
        
        # Format results
        products = []
        for row in results:
            product = {
                'product_id': row.product_id,
                'image_filename': row.image_filename,
                'gcs_uri': row.gcs_uri,
                'image_url': convert_gcs_uri_to_url(row.gcs_uri),
                'similarity_score': float(row.similarity_score) if row.similarity_score else 0,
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
                'taxonomy_description': row.taxonomy_description,
            }
            products.append(product)
        
        return products
        
    except Exception as e:
        print(f"Error in search_by_text: {e}")
        raise

@search_bp.route('/api/search', methods=['POST'])
def search_products():
    """
    Search endpoint for natural language product search.
    
    Request body:
    {
        "query": "text description of product"
    }
    
    Response:
    {
        "products": [...],
        "count": 20,
        "query": "original query"
    }
    """
    try:
        data = request.get_json()
        
        if not data or 'query' not in data:
            return jsonify({'error': 'Query text is required'}), 400
        
        query_text = data['query'].strip()
        
        if not query_text:
            return jsonify({'error': 'Query text cannot be empty'}), 400
        
        # Perform search
        products = search_by_text(query_text, limit=20)
        
        return jsonify({
            'products': products,
            'count': len(products),
            'query': query_text
        })
    
    except Exception as e:
        print(f"Error in search endpoint: {e}")
        return jsonify({'error': str(e)}), 500

