"""
Check a specific product's attributes in detail.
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
print("DETAILED PRODUCT ATTRIBUTE CHECK")
print("=" * 80)

# Get a sample of brown trousers products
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
WHERE colour = 'Brown'
AND garment_lower_body = 'Trousers'
LIMIT 5
"""

results = list(client.query(query).result())

for product in results:
    print(f"\n{'='*80}")
    print(f"Product: {product.product_id}")
    print(f"{'='*80}")
    
    attributes = {
        'garment_lower_body': product.garment_lower_body,
        'garment_upper_body': product.garment_upper_body,
        'garment_full_body': product.garment_full_body,
        'shoes': product.shoes,
        'style': product.style,
        'fit': product.fit,
        'shape': product.shape,
        'garment_length': product.garment_length,
        'sleeve_length': product.sleeve_length,
        'front_closure': product.front_closure,
        'collar_style': product.collar_style,
        'neckline_style': product.neckline_style,
        'waist_rise': product.waist_rise,
        'waistband_solution': product.waistband_solution,
        'detail': product.detail,
        'heel_type_shoes': product.heel_type_shoes,
        'toe_shape_shoes': product.toe_shape_shoes,
        'all_over_pattern': product.all_over_pattern,
        'placement_graphics': product.placement_graphics,
        'key_material_textile_jersey': product.key_material_textile_jersey,
        'key_material_textile_knitted': product.key_material_textile_knitted,
        'key_material_textile_woven': product.key_material_textile_woven,
        'key_material_leather': product.key_material_leather,
        'colour': product.colour,
        'colour_values': product.colour_values,
    }
    
    non_null_count = 0
    for key, value in attributes.items():
        if value is not None:
            print(f"  ✓ {key}: {value}")
            non_null_count += 1
    
    print(f"\n  Total attributes: {non_null_count} out of 25")
    print()

print("=" * 80)

