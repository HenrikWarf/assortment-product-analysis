# Assortment Gap Analysis Tool

A sophisticated AI-powered tool for analyzing fashion product assortments and identifying gaps using Google Cloud Vertex AI and Gemini.

## Overview

This tool helps fashion retailers:
1. **Extract taxonomy** from product images using Gemini AI
2. **Compare new products** against existing assortment
3. **Identify gaps** in product coverage
4. **Make data-driven** merchandising decisions

## Features

- 🤖 **AI-Powered Taxonomy Extraction**: Uses Gemini 2.5 Flash to analyze product images
- 📊 **Comprehensive Gap Analysis**: Identifies missing and rare attributes
- 🔍 **Similarity Search**: Finds similar products in your assortment
- 📈 **Coverage Scoring**: Quantifies how well your assortment covers new products
- 🎨 **Modern Web UI**: Beautiful, responsive interface for analysis

## Architecture

```
┌─────────────────┐
│  Product Images │
│   (GCS Bucket)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐      ┌──────────────────┐
│  Gemini Vision  │─────►│   Taxonomy       │
│      API        │      │   Extraction     │
└─────────────────┘      └────────┬─────────┘
                                  │
                                  ▼
                         ┌──────────────────┐
                         │    BigQuery      │
                         │  product_taxonomy│
                         └────────┬─────────┘
                                  │
                         ┌────────▼─────────┐
                         │   Flask API      │
                         │  (Gap Analysis)  │
                         └────────┬─────────┘
                                  │
                         ┌────────▼─────────┐
                         │   Web Frontend   │
                         │  (HTML/JS/CSS)   │
                         └──────────────────┘
```

## Setup Instructions

### Prerequisites

- Python 3.10+
- Google Cloud Project with:
  - BigQuery API enabled
  - Vertex AI API enabled
  - Cloud Storage bucket for images
  - Service Account with appropriate permissions

### 1. Clone and Setup Environment

```bash
cd assortment-gap
python -m venv venv

# Windows
.\venv\Scripts\Activate.ps1

# Linux/Mac
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure Environment Variables

Create a `.env` file in the project root:

```env
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_REGION=us-central1
BIGQUERY_DATASET=products
BIGQUERY_TABLE=synthetic_products
GEMINI_MODEL=gemini-2.5-flash
GEMINI_IMAGE_MODEL=gemini-2.5-flash-image
GOOGLE_APPLICATION_CREDENTIALS=path/to/your/service-account-key.json
```

### 3. Setup BigQuery Tables

```bash
# Create the taxonomy table
python create_taxonomy_table.py
```

### 4. Extract Taxonomy from Existing Products

```bash
# Test with 1 product
python extract_taxonomy.py --test

# Process first 10 products
python extract_taxonomy.py --limit 10

# Process all products
python extract_taxonomy.py
```

### 5. Run the Application

```bash
# Start the API server
python api.py
```

Open your browser to `http://localhost:5000`

## Usage

### Web Interface

1. **Upload Image**: Click or drag-and-drop a fashion product image
2. **Analyze**: Click "Analyze Product" to extract taxonomy
3. **Review Results**:
   - View extracted taxonomy attributes
   - See coverage score (how well your assortment covers this product)
   - Identify missing attributes
   - Find similar products in your assortment

### API Endpoints

#### POST /api/analyze
Analyze a product image and find gaps.

```bash
curl -X POST -F "image=@product.jpg" http://localhost:5000/api/analyze
```

Response:
```json
{
  "success": true,
  "uploaded_image_taxonomy": {
    "garment_upper_body": "Blazer",
    "fit": "Oversized",
    "colour": "Beige",
    ...
  },
  "similar_products": [...],
  "gap_analysis": {
    "coverage_score": 75.5,
    "missing_in_assortment": [...],
    "unique_attributes": [...]
  }
}
```

#### GET /api/products
Get all products with taxonomy.

```bash
curl http://localhost:5000/api/products?limit=50
```

## Taxonomy Structure

The tool extracts 25 taxonomy attributes:

**Garment Types:**
- Garment Lower Body (Jeans, Trousers, Shorts, etc.)
- Garment Upper Body (Blazer, Shirt, T-shirt, etc.)
- Garment Full Body (Dress, Jumpsuit, etc.)
- Shoes (Sneakers, Boots, etc.)

**Style Attributes:**
- Style, Fit, Shape
- Garment Length, Sleeve Length
- Front Closure, Collar Style, Neckline Style
- Waist Rise, Waistband Solution
- Detail, Heel Type, Toe Shape

**Patterns & Materials:**
- All-over Pattern, Placement Graphics
- Key Material - Jersey, Knitted, Woven, Leather

**Color:**
- Colour, Colour Values

## Project Structure

```
assortment-gap/
├── extract_taxonomy.py      # Main extraction script
├── create_taxonomy_table.py # BigQuery table setup
├── api.py                   # Flask API backend
├── explore_bigquery.py      # Database exploration tool
├── verify_taxonomy.py       # Verification script
├── requirements.txt         # Python dependencies
├── .env                     # Environment variables (create this)
├── Taxonomy Excel(Taxonomy Clothing & Shoes).csv  # Taxonomy reference
├── static/
│   ├── index.html          # Web interface
│   ├── style.css           # Styling
│   └── app.js              # Frontend logic
└── README.md               # This file
```

## BigQuery Schema

### products.synthetic_products (Source Data)
- product_id, image_filename, gcs_uri
- product_name, brand_name, category, subcategory
- base_color, secondary_color, pattern, fabric
- fit, sleeve_length, neck_style, season, etc.

### products.product_taxonomy (Extracted Taxonomy)
- product_id, image_filename, gcs_uri
- 25 taxonomy attribute fields
- extraction_timestamp, gemini_model, extraction_status

## Batch Processing

The extraction script includes:
- **Resume capability**: Skips already processed products
- **Rate limiting**: 2-second delay between API calls
- **Batch inserts**: Writes to BigQuery every 10 products
- **Error handling**: Continues on failures, logs errors

```bash
# Process in batches
python extract_taxonomy.py --limit 50
python extract_taxonomy.py --limit 50 --offset 50
python extract_taxonomy.py --limit 50 --offset 100
```

## Gap Analysis Algorithm

1. **Attribute Matching**: Compares uploaded product taxonomy against assortment
2. **Scoring**: Calculates percentage match for each attribute
3. **Classification**:
   - **Missing** (0% match): Attribute not found in any similar product
   - **Rare** (<20% match): Attribute found in <20% of similar products
   - **Covered** (≥20% match): Well represented in assortment
4. **Coverage Score**: Overall percentage of attributes covered by assortment

## Performance Considerations

- **Gemini API**: ~2-3 seconds per image analysis
- **Rate Limits**: 60 requests/minute (adjustable with sleep timer)
- **Batch Size**: 10 products per BigQuery insert
- **Total Time**: ~30 minutes for 600 products (with rate limiting)

## Troubleshooting

### "Model not found" error
- Ensure Vertex AI API is enabled
- Check if `gemini-2.5-flash-image` is available in your region
- Try `gemini-1.5-flash` or `gemini-1.5-pro` instead

### "Permission denied" errors
- Verify service account has these roles:
  - BigQuery Admin
  - Vertex AI User
  - Storage Object Viewer

### Images not loading in frontend
- Check GCS bucket permissions (public read or signed URLs)
- Verify CORS is enabled on the bucket
- Update `gcs_uri` paths if needed

## Future Enhancements

- [ ] Vector embeddings for semantic similarity
- [ ] Real-time product recommendations
- [ ] Historical gap trend analysis
- [ ] Multi-brand comparison
- [ ] Export reports to PDF/Excel
- [ ] Integration with product catalogs

## Technologies Used

- **Backend**: Python, Flask
- **AI/ML**: Google Vertex AI, Gemini 2.5 Flash
- **Database**: Google BigQuery
- **Storage**: Google Cloud Storage
- **Frontend**: HTML5, CSS3, Vanilla JavaScript

## License

MIT

## Support

For questions or issues, please contact your development team.

---

**Built with ❤️ using Google Cloud AI**

