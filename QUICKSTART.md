# Quick Start Guide

Get the Assortment Gap Analysis tool up and running in minutes!

## Step 1: Environment Setup (Already Done ✓)

```bash
# Virtual environment created
# Dependencies installed
# .env file configured (user needs to create this)
```

## Step 2: Verify Your .env File

Create a `.env` file with these values:

```env
GOOGLE_CLOUD_PROJECT=ml-developer-project-fe07
GOOGLE_CLOUD_REGION=us-central1
BIGQUERY_DATASET=products
BIGQUERY_TABLE=synthetic_products
GEMINI_MODEL=gemini-2.5-flash
GEMINI_IMAGE_MODEL=gemini-2.5-flash-image
GOOGLE_APPLICATION_CREDENTIALS=C:\Users\henri\Documents\projects\assortment-gap\sa\ml-developer-project-fe07-8b97033e35a7.json
```

## Step 3: Initialize Database (Already Done ✓)

```bash
# BigQuery table created: product_taxonomy
# Schema: 32 fields including all taxonomy attributes
```

## Step 4: Extract Taxonomy from Products

Choose your approach:

### Option A: Test First (Recommended)
```bash
python extract_taxonomy.py --test
```
This processes 1 product to verify everything works.

### Option B: Process in Batches
```bash
# Process 50 products at a time
python extract_taxonomy.py --limit 50

# Continue with next batch
python extract_taxonomy.py --limit 50 --offset 50
```

### Option C: Process All (~630 products)
```bash
python extract_taxonomy.py
```
⏱️ This will take approximately 30-40 minutes due to rate limiting.

## Step 5: Start the Application

```bash
python api.py
```

Then open your browser to: **http://localhost:5000**

## What You Can Do Now

### 1. Upload & Analyze
- Upload a fashion product image
- See extracted taxonomy attributes
- Get instant gap analysis

### 2. View Coverage Score
- See how well your assortment covers the new product
- Identify missing attributes
- Find rare attributes

### 3. Browse Similar Products
- Discover similar products in your assortment
- See match scores
- Review taxonomy tags

## Expected Output

When running extraction:
```
================================================================================
FASHION PRODUCT TAXONOMY EXTRACTION
================================================================================
Project: ml-developer-project-fe07
Region: us-central1
Model: gemini-2.5-flash-image
...
[1/629] Processing SYN-00963C7E...
  ✓ Extracted taxonomy
  ✓ Inserted 1 rows into BigQuery
```

When starting the API:
```
 * Running on http://0.0.0.0:5000
 * Debug mode: on
```

## Verify Installation

Run these commands to check your setup:

```bash
# Check BigQuery table
python verify_taxonomy.py

# Check API health
curl http://localhost:5000/health

# Check products endpoint
curl http://localhost:5000/api/products?limit=5
```

## Troubleshooting

### "No module named 'google'"
```bash
# Activate virtual environment first
.\venv\Scripts\Activate.ps1
```

### ".env file not found"
Create the `.env` file in the project root with your credentials.

### "Table already exists"
That's fine! The table was already created successfully.

### "Rate limit exceeded"
The script includes 2-second delays. If you still hit limits, increase the delay in `extract_taxonomy.py`.

## Next Steps

1. **Extract more products**: Run extraction for your full dataset
2. **Test the frontend**: Upload test images through the web UI
3. **Review results**: Check gap analysis for insights
4. **Customize**: Adjust taxonomy or add new features

## Need Help?

- Check `README.md` for detailed documentation
- Review error messages in the console
- Verify BigQuery permissions
- Ensure Vertex AI API is enabled

---

🎉 **You're ready to go!** Start analyzing your fashion assortment gaps with AI.

