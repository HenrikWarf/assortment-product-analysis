"""
Check how complete the existing taxonomy data is in the database.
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
print("DATA COMPLETENESS CHECK")
print("=" * 80)

# Check attribute coverage
query = f"""
SELECT 
    COUNT(*) as total,
    COUNT(garment_lower_body) as has_garment_lower,
    COUNT(garment_length) as has_length,
    COUNT(front_closure) as has_closure,
    COUNT(waist_rise) as has_waist,
    COUNT(shape) as has_shape,
    COUNT(key_material_leather) as has_material,
    COUNT(colour) as has_colour,
    COUNT(fit) as has_fit
FROM `{table_id}`
WHERE extraction_status = 'SUCCESS'
"""

result = list(client.query(query).result())[0]

print(f"\nTotal Products: {result.total}")
print("\nAttribute Coverage:")
print(f"  Garment Lower Body: {result.has_garment_lower} ({result.has_garment_lower/result.total*100:.1f}%)")
print(f"  Colour: {result.has_colour} ({result.has_colour/result.total*100:.1f}%)")
print(f"  Fit: {result.has_fit} ({result.has_fit/result.total*100:.1f}%)")
print(f"  Garment Length: {result.has_length} ({result.has_length/result.total*100:.1f}%)")
print(f"  Front Closure: {result.has_closure} ({result.has_closure/result.total*100:.1f}%)")
print(f"  Waist Rise: {result.has_waist} ({result.has_waist/result.total*100:.1f}%)")
print(f"  Shape: {result.has_shape} ({result.has_shape/result.total*100:.1f}%)")
print(f"  Material (Leather): {result.has_material} ({result.has_material/result.total*100:.1f}%)")

# Check average attributes per product
query2 = f"""
SELECT product_id,
    (CASE WHEN garment_lower_body IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN garment_upper_body IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN garment_full_body IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN shoes IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN style IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN fit IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN shape IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN garment_length IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN sleeve_length IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN front_closure IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN collar_style IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN neckline_style IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN waist_rise IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN waistband_solution IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN detail IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN heel_type_shoes IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN toe_shape_shoes IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN all_over_pattern IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN placement_graphics IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN key_material_textile_jersey IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN key_material_textile_knitted IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN key_material_textile_woven IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN key_material_leather IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN colour IS NOT NULL THEN 1 ELSE 0 END +
     CASE WHEN colour_values IS NOT NULL THEN 1 ELSE 0 END) as attr_count
FROM `{table_id}`
WHERE extraction_status = 'SUCCESS'
"""

results = list(client.query(query2).result())
avg_attrs = sum(r.attr_count for r in results) / len(results)

print(f"\n{'=' * 80}")
print(f"Average Attributes per Product: {avg_attrs:.1f} out of 25 possible")
print(f"{'=' * 80}")

# Sample product comparison
print("\nSample Product Detail:")
query3 = f"""
SELECT 
    product_id,
    garment_lower_body,
    garment_length,
    front_closure,
    waist_rise,
    shape,
    key_material_leather,
    colour,
    colour_values,
    fit
FROM `{table_id}`
WHERE garment_lower_body = 'Trousers'
AND colour = 'Brown'
LIMIT 1
"""

sample = list(client.query(query3).result())
if sample:
    s = sample[0]
    print(f"\nProduct: {s.product_id}")
    print(f"  Garment Lower: {s.garment_lower_body}")
    print(f"  Colour: {s.colour} ({s.colour_values})")
    print(f"  Fit: {s.fit}")
    print(f"  Garment Length: {s.garment_length}")
    print(f"  Front Closure: {s.front_closure}")
    print(f"  Waist Rise: {s.waist_rise}")
    print(f"  Shape: {s.shape}")
    print(f"  Material: {s.key_material_leather}")

print("\n" + "=" * 80)

