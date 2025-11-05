"""
Check the specific product SYN-E1862002 that the user tested.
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
print("CHECKING PRODUCT: SYN-E1862002")
print("=" * 80)

# Check if this product exists and how many times
query = f"""
SELECT 
    product_id,
    extraction_timestamp,
    garment_lower_body,
    garment_upper_body,
    colour,
    colour_values,
    fit,
    collar_style,
    detail,
    front_closure,
    garment_length,
    key_material_textile_knitted,
    key_material_textile_woven,
    neckline_style,
    sleeve_length,
    waist_rise
FROM `{table_id}`
WHERE product_id = 'SYN-E1862002'
ORDER BY extraction_timestamp DESC
"""

results = list(client.query(query).result())

print(f"\nFound {len(results)} record(s) for this product:\n")

for idx, row in enumerate(results, 1):
    print(f"Record #{idx}:")
    print(f"  Timestamp: {row.extraction_timestamp}")
    
    attrs = {
        'garment_lower_body': row.garment_lower_body,
        'garment_upper_body': row.garment_upper_body,
        'colour': row.colour,
        'colour_values': row.colour_values,
        'fit': row.fit,
        'collar_style': row.collar_style,
        'detail': row.detail,
        'front_closure': row.front_closure,
        'garment_length': row.garment_length,
        'key_material_textile_knitted': row.key_material_textile_knitted,
        'key_material_textile_woven': row.key_material_textile_woven,
        'neckline_style': row.neckline_style,
        'sleeve_length': row.sleeve_length,
        'waist_rise': row.waist_rise,
    }
    
    count = 0
    for key, val in attrs.items():
        if val is not None:
            print(f"    ✓ {key}: {val}")
            count += 1
    
    print(f"  Total: {count} attributes\n")

print("=" * 80)

