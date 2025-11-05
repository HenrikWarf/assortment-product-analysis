// API Configuration
const API_BASE_URL = 'http://localhost:5000';

// State
let selectedFile = null;

// DOM Elements
const uploadArea = document.getElementById('uploadArea');
const imageInput = document.getElementById('imageInput');
const analyzeBtn = document.getElementById('analyzeBtn');
const loadingIndicator = document.getElementById('loadingIndicator');
const resultsSection = document.getElementById('resultsSection');
const uploadedImg = document.getElementById('uploadedImg');
const taxonomyList = document.getElementById('taxonomyList');
const coverageScore = document.getElementById('coverageScore');
const missingAttributes = document.getElementById('missingAttributes');
const rareAttributes = document.getElementById('rareAttributes');
const similarProducts = document.getElementById('similarProducts');
const similarCount = document.getElementById('similarCount');

// Event Listeners
uploadArea.addEventListener('click', () => imageInput.click());
imageInput.addEventListener('change', handleFileSelect);
analyzeBtn.addEventListener('click', analyzeProduct);

// Drag and drop
uploadArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadArea.classList.add('drag-over');
});

uploadArea.addEventListener('dragleave', () => {
    uploadArea.classList.remove('drag-over');
});

uploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadArea.classList.remove('drag-over');
    
    const file = e.dataTransfer.files[0];
    if (file && file.type.startsWith('image/')) {
        handleFile(file);
    }
});

function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) {
        handleFile(file);
    }
}

function handleFile(file) {
    selectedFile = file;
    
    // Show preview
    const reader = new FileReader();
    reader.onload = (e) => {
        uploadArea.innerHTML = `
            <div class="uploaded-image-preview">
                <img src="${e.target.result}" alt="Preview">
                <p style="margin-top: 10px; color: #27ae60; font-weight: bold;">✓ Image loaded</p>
            </div>
        `;
    };
    reader.readAsDataURL(file);
    
    // Enable analyze button
    analyzeBtn.disabled = false;
}

async function analyzeProduct() {
    if (!selectedFile) return;
    
    // Hide results and show loading
    resultsSection.classList.add('hidden');
    loadingIndicator.classList.remove('hidden');
    analyzeBtn.disabled = true;
    
    try {
        // Create FormData
        const formData = new FormData();
        formData.append('image', selectedFile);
        
        // Call API
        const response = await fetch(`${API_BASE_URL}/api/analyze`, {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            throw new Error(`API error: ${response.statusText}`);
        }
        
        const data = await response.json();
        
        // Display results
        displayResults(data);
        
    } catch (error) {
        console.error('Error analyzing product:', error);
        alert('Failed to analyze product. Please try again.\n\nError: ' + error.message);
    } finally {
        loadingIndicator.classList.add('hidden');
        analyzeBtn.disabled = false;
    }
}

function displayResults(data) {
    // Show uploaded image
    const reader = new FileReader();
    reader.onload = (e) => {
        uploadedImg.src = e.target.result;
    };
    reader.readAsDataURL(selectedFile);
    
    // Display taxonomy
    displayTaxonomy(data.uploaded_image_taxonomy);
    
    // Display similar products (MOVED UP - show before gap analysis)
    displaySimilarProducts(data.similar_products);
    
    // Display gap analysis (with similar products for insights)
    displayGapAnalysis(data.gap_analysis, data.similar_products);
    
    // Show results section
    resultsSection.classList.remove('hidden');
    
    // Scroll to results
    resultsSection.scrollIntoView({ behavior: 'smooth' });
}

function displayTaxonomy(taxonomy) {
    taxonomyList.innerHTML = '';
    
    // Filter and display non-null attributes
    const displayedAttributes = Object.entries(taxonomy)
        .filter(([key, value]) => value && value !== 'null')
        .map(([key, value]) => {
            const label = key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
            return { label, value };
        });
    
    if (displayedAttributes.length === 0) {
        taxonomyList.innerHTML = '<p class="empty-state">No attributes extracted</p>';
        return;
    }
    
    displayedAttributes.forEach(({ label, value }) => {
        const item = document.createElement('div');
        item.className = 'taxonomy-item';
        item.innerHTML = `
            <div class="taxonomy-label">${label}:</div>
            <div class="taxonomy-value">${value}</div>
        `;
        taxonomyList.appendChild(item);
    });
}

function displayBestMatch(bestMatch, concentration) {
    const bestMatchSection = document.getElementById('bestMatchSection');
    
    if (!bestMatch) {
        bestMatchSection.classList.add('hidden');
        return;
    }
    
    // Show the section
    bestMatchSection.classList.remove('hidden');
    
    // Set product info
    document.getElementById('bestMatchProductId').textContent = bestMatch.product_id;
    document.getElementById('bestMatchCoverage').textContent = `${bestMatch.coverage_percentage}%`;
    document.getElementById('bestMatchCount').textContent = `${bestMatch.matched_attributes}/${bestMatch.total_attributes}`;
    
    // Set image
    const bestMatchImage = document.getElementById('bestMatchImage');
    bestMatchImage.src = bestMatch.image_url || bestMatch.gcs_uri;
    bestMatchImage.onerror = function() {
        this.src = 'data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 width=%22200%22 height=%22200%22><rect fill=%22%23e8eaed%22 width=%22200%22 height=%22200%22/><text x=%2250%%22 y=%2250%%22 font-family=%22Arial%22 font-size=%2214%22 fill=%22%235f6368%22 text-anchor=%22middle%22 dy=%22.3em%22>No Image</text></svg>';
    };
    
    // Set concentration badge
    const concentrationEl = document.getElementById('bestMatchConcentration');
    let concentrationText = '';
    let concentrationClass = '';
    
    if (concentration === 'highly_concentrated') {
        concentrationText = '✅ Highly Concentrated - You already have this product!';
        concentrationClass = 'concentration-high';
    } else if (concentration === 'concentrated') {
        concentrationText = '✅ Concentrated - Close match in your assortment';
        concentrationClass = 'concentration-good';
    } else if (concentration === 'moderate') {
        concentrationText = '⚠️ Moderate - Partial coverage';
        concentrationClass = 'concentration-moderate';
    } else {
        concentrationText = '🚨 Dispersed - True gap in assortment';
        concentrationClass = 'concentration-dispersed';
    }
    
    concentrationEl.textContent = concentrationText;
    concentrationEl.className = `best-match-concentration ${concentrationClass}`;
}

function displayGapAnalysis(gapAnalysis, similarProducts) {
    // Coverage score - new design with AVERAGE percentage
    const score = gapAnalysis.coverage_score || 0;
    const weightedScore = gapAnalysis.weighted_coverage_score || 0;
    coverageScore.textContent = `${Math.round(score)}%`;
    
    const scoreDescription = document.getElementById('scoreDescription');
    if (score >= 70) {
        scoreDescription.textContent = `Average ${score}% representation across all attributes - Good coverage`;
    } else if (score >= 40) {
        scoreDescription.textContent = `Average ${score}% representation - Moderate gaps in assortment`;
    } else {
        scoreDescription.textContent = `Average ${score}% representation - Significant opportunity to expand`;
    }
    
    // Display Best Match Product (NEW)
    displayBestMatch(gapAnalysis.best_match_product, gapAnalysis.coverage_concentration);
    
    // Generate Insights & Recommendations (NEW)
    generateInsights(gapAnalysis, similarProducts, score);
    
    // Critical Gaps (0% - Not in ANY product)
    const criticalGaps = gapAnalysis.critical_gaps || [];
    const veryRare = gapAnalysis.very_rare_attributes || [];
    const rare = gapAnalysis.rare_attributes || [];
    
    // Display Missing/Critical Gaps
    missingAttributes.innerHTML = '';
    if (criticalGaps.length > 0) {
        criticalGaps.forEach(attr => {
            const item = document.createElement('div');
            item.className = 'attribute-item critical';
            const label = attr.attribute.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
            item.innerHTML = `
                <div class="attribute-name">${label}</div>
                <div class="attribute-value">
                    ${attr.value} 
                    <span class="attribute-percentage critical">0 of ${attr.total_products} products</span>
                </div>
                <div class="representation-badge critical">Critical Gap</div>
            `;
            missingAttributes.appendChild(item);
        });
    }
    
    // Very Rare (<5%)
    if (veryRare.length > 0) {
        veryRare.forEach(attr => {
            const item = document.createElement('div');
            item.className = 'attribute-item very-rare';
            const label = attr.attribute.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
            item.innerHTML = `
                <div class="attribute-name">${label}</div>
                <div class="attribute-value">
                    ${attr.value} 
                    <span class="attribute-percentage very-rare">${attr.match_count} of ${attr.total_products} (${attr.match_percentage}%)</span>
                </div>
                <div class="representation-badge very-rare">Very Rare</div>
            `;
            missingAttributes.appendChild(item);
        });
    }
    
    if (criticalGaps.length === 0 && veryRare.length === 0) {
        missingAttributes.innerHTML = '<p class="empty-state">✓ No critical gaps found!</p>';
    }
    
    // Display Rare attributes (5-20%)
    rareAttributes.innerHTML = '';
    if (rare.length > 0) {
        rare.forEach(attr => {
            const item = document.createElement('div');
            item.className = 'attribute-item rare';
            const label = attr.attribute.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
            item.innerHTML = `
                <div class="attribute-name">${label}</div>
                <div class="attribute-value">
                    ${attr.value} 
                    <span class="attribute-percentage rare">${attr.match_count} of ${attr.total_products} (${attr.match_percentage}%)</span>
                </div>
                <div class="representation-badge rare">Underrepresented</div>
            `;
            rareAttributes.appendChild(item);
        });
    } else {
        rareAttributes.innerHTML = '<p class="empty-state">No rare attributes found</p>';
    }
}

function generateInsights(gapAnalysis, similarProducts, score) {
    const insightsContent = document.getElementById('insightsContent');
    const insights = [];
    
    const critical = gapAnalysis.critical_gaps || [];
    const veryRare = gapAnalysis.very_rare_attributes || [];
    const rare = gapAnalysis.rare_attributes || [];
    const underrepresented = gapAnalysis.underrepresented || [];
    const wellRepresented = gapAnalysis.well_represented || [];
    
    // NEW: Best Match Analysis - Shows if coverage is concentrated or dispersed
    const bestMatch = gapAnalysis.best_match_product;
    const bestMatchCoverage = gapAnalysis.best_match_coverage || 0;
    const concentration = gapAnalysis.coverage_concentration || 'dispersed';
    
    // Insight 1: CONCENTRATION vs DISPERSION (Most Important!)
    if (bestMatch) {
        if (concentration === 'highly_concentrated' || concentration === 'concentrated') {
            // One product covers most attributes - LOW RISK
            insights.push({
                title: '✅ Low Risk Expansion Opportunity',
                description: `<strong>Best Match: ${bestMatch.product_id}</strong> covers ${bestMatch.matched_attributes} of ${bestMatch.total_attributes} attributes (${bestMatchCoverage}%). You essentially already have this product!`,
                recommendation: `<strong>Action:</strong> Low risk expansion - Simply add variants to your existing <strong>${bestMatch.product_id}</strong> product line. Missing only ${bestMatch.total_attributes - bestMatch.matched_attributes} attribute${bestMatch.total_attributes - bestMatch.matched_attributes > 1 ? 's' : ''}.`
            });
        } else if (concentration === 'moderate') {
            // Moderate concentration - MEDIUM RISK
            insights.push({
                title: '⚠️ Moderate Gap - Hybrid Opportunity',
                description: `<strong>Best Match: ${bestMatch.product_id}</strong> covers ${bestMatchCoverage}% of attributes. Coverage is moderate - you have some of this product but it's not concentrated in one item.`,
                recommendation: `<strong>Action:</strong> Medium risk - Could expand existing lines or create a new variant. Evaluate ${bestMatch.product_id} as a starting point.`
            });
        } else {
            // Dispersed - HIGH RISK
            insights.push({
                title: '🚨 True Gap - New Product Category',
                description: `<strong>Dispersed Coverage:</strong> Best match (${bestMatch.product_id}) only covers ${bestMatchCoverage}% of attributes. Attributes are scattered across ${gapAnalysis.attribute_details?.length || 0} different products.`,
                recommendation: `<strong>Action:</strong> High risk - This is essentially a NEW product category for you. Requires R&D, new supply chain, and market validation.`
            });
        }
    }
    
    // Insight 2: Overall Average Coverage (Secondary context)
    if (score >= 70) {
        insights.push({
            title: 'Strong Average Representation',
            description: `Average ${Math.round(score)}% representation across all attributes in your assortment.`,
            recommendation: '<strong>Context:</strong> Attributes are well-distributed across your product catalog.'
        });
    } else if (score >= 40) {
        insights.push({
            title: 'Moderate Average Representation',
            description: `Average ${Math.round(score)}% representation - mixed coverage across attributes.`,
            recommendation: '<strong>Context:</strong> Some attributes are common, others are rare or missing.'
        });
    } else {
        insights.push({
            title: 'Low Average Representation',
            description: `Only ${Math.round(score)}% average representation across attributes.`,
            recommendation: '<strong>Context:</strong> Most attributes are missing or very rare in your assortment.'
        });
    }
    
    // Insight 3: Critical Gaps (0% - completely missing)
    if (critical.length > 0) {
        const criticalValues = critical.map(m => `${m.value}`).slice(0, 3).join(', ');
        const more = critical.length > 3 ? ` and ${critical.length - 3} more` : '';
        
        insights.push({
            title: 'Critical Gaps - Not in Any Product',
            description: `${critical.length} attribute${critical.length > 1 ? 's' : ''} not found in ANY of the 20 similar products: ${criticalValues}${more}.`,
            recommendation: '<strong>High Priority:</strong> These are completely absent from your assortment. Strong opportunity to differentiate and attract new customer segments.'
        });
    }
    
    // Insight 4: Very Rare (<5%)
    if (veryRare.length > 0) {
        const veryRareValues = veryRare.map(v => `${v.value} (${v.match_count}/${v.total_products})`).slice(0, 3).join(', ');
        const more = veryRare.length > 3 ? ` and ${veryRare.length - 3} more` : '';
        
        insights.push({
            title: 'Very Rare Attributes (<5% representation)',
            description: `${veryRare.length} attribute${veryRare.length > 1 ? 's are' : ' is'} in less than 1 out of 20 products: ${veryRareValues}${more}.`,
            recommendation: '<strong>Medium Priority:</strong> Barely represented - significant opportunity to expand these variants.'
        });
    }
    
    // Insight 5: Underrepresented (5-20%)
    if (rare.length > 0) {
        const avgPercentage = (rare.reduce((sum, r) => sum + r.match_percentage, 0) / rare.length).toFixed(1);
        const rareValues = rare.map(r => `${r.value} (${r.match_percentage}%)`).slice(0, 3).join(', ');
        const more = rare.length > 3 ? ` and ${rare.length - 3} more` : '';
        
        insights.push({
            title: `Underrepresented Attributes (${avgPercentage}% avg representation)`,
            description: `${rare.length} attribute${rare.length > 1 ? 's are' : ' is'} found in only 5-20% of products: ${rareValues}${more}.`,
            recommendation: '<strong>Expansion Opportunity:</strong> These exist but are rare - easy wins to expand these proven variants.'
        });
    }
    
    // Insight 6: Well Represented (50%+)
    if (wellRepresented.length > 0) {
        const avgPercentage = (wellRepresented.reduce((sum, w) => sum + w.match_percentage, 0) / wellRepresented.length).toFixed(1);
        
        insights.push({
            title: `Well Represented Attributes (${avgPercentage}% avg)`,
            description: `${wellRepresented.length} attribute${wellRepresented.length > 1 ? 's are' : ' is'} well covered in your assortment (50%+ representation).`,
            recommendation: '<strong>Good Coverage:</strong> These attributes don\'t need immediate attention.'
        });
    }
    
    // Insight 7: Similarity vs Coverage Explanation
    if (similarProducts && similarProducts.length > 0) {
        const avgSimilarity = similarProducts.reduce((sum, p) => sum + (p.similarity_score || 0), 0) / similarProducts.length;
        const similarityPercent = Math.round(avgSimilarity * 100);
        
        if (similarityPercent >= 80 && score < 50) {
            insights.push({
                title: 'High Semantic Similarity, Low Attribute Coverage',
                description: `Products have ${similarityPercent}% semantic similarity (same category), but only ${Math.round(score)}% average attribute representation. You sell this type of product, but not in these specific variations.`,
                recommendation: '<strong>Perfect Opportunity:</strong> Low risk to expand - you already have the category infrastructure and customer base.'
            });
        }
    }
    
    // Render insights
    if (insights.length === 0) {
        insightsContent.innerHTML = '<p class="empty-state">No specific insights available</p>';
        return;
    }
    
    insightsContent.innerHTML = insights.map(insight => `
        <div class="insight-item">
            <div class="insight-title">${insight.title}</div>
            <div class="insight-description">${insight.description}</div>
            <div class="insight-recommendation">${insight.recommendation}</div>
        </div>
    `).join('');
}

function displaySimilarProducts(products) {
    similarCount.textContent = products.length;
    similarProducts.innerHTML = '';
    
    if (products.length === 0) {
        similarProducts.innerHTML = '<p class="empty-state">No similar products found</p>';
        return;
    }
    
    products.forEach(product => {
        const card = document.createElement('div');
        card.className = 'product-card';
        
        // Make card clickable
        card.onclick = () => showProductModal(product);
        
        // Extract key attributes for display
        const tags = [];
        if (product.taxonomy.garment_upper_body) tags.push(product.taxonomy.garment_upper_body);
        if (product.taxonomy.garment_lower_body) tags.push(product.taxonomy.garment_lower_body);
        if (product.taxonomy.colour) tags.push(product.taxonomy.colour);
        
        const tagsHtml = tags.slice(0, 3).map(tag => 
            `<span class="tag">${tag}</span>`
        ).join('');
        
        // Show similarity score if available (embedding-based), otherwise match score
        let scoreHtml = '';
        if (product.similarity_score !== undefined) {
            const percentage = Math.round(product.similarity_score * 100);
            scoreHtml = `<span class="match-score-badge">${percentage}% similar</span>`;
        } else if (product.match_score !== undefined) {
            scoreHtml = `<span class="match-score-badge">${product.match_score} matches</span>`;
        }
        
        card.innerHTML = `
            <img class="product-image" src="${product.image_url || product.gcs_uri}" alt="${product.product_id}" 
                 onerror="this.src='data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 width=%22200%22 height=%22200%22><rect fill=%22%23e8eaed%22 width=%22200%22 height=%22200%22/><text x=%2250%%22 y=%2250%%22 font-family=%22Arial%22 font-size=%2214%22 fill=%22%235f6368%22 text-anchor=%22middle%22 dy=%22.3em%22>No Image</text></svg>'">
            <div class="product-info">
                <div class="product-id">${product.product_id}</div>
                ${scoreHtml}
                <div class="product-tags">${tagsHtml}</div>
            </div>
        `;
        
        similarProducts.appendChild(card);
    });
}

function showProductModal(product) {
    const modal = document.getElementById('productModal');
    const modalProductId = document.getElementById('modalProductId');
    const modalSimilarityBadge = document.getElementById('modalSimilarityBadge');
    const modalProductImage = document.getElementById('modalProductImage');
    const modalTaxonomyList = document.getElementById('modalTaxonomyList');
    
    // Set product ID
    modalProductId.textContent = product.product_id;
    
    // Set similarity/match score
    if (product.similarity_score !== undefined) {
        const percentage = Math.round(product.similarity_score * 100);
        modalSimilarityBadge.textContent = `${percentage}% Similar (Embedding Score: ${product.similarity_score.toFixed(4)})`;
        modalSimilarityBadge.style.display = 'inline-block';
    } else if (product.match_score !== undefined) {
        modalSimilarityBadge.textContent = `${product.match_score} Matching Attributes`;
        modalSimilarityBadge.style.display = 'inline-block';
    } else {
        modalSimilarityBadge.style.display = 'none';
    }
    
    // Set image
    modalProductImage.src = product.image_url || product.gcs_uri;
    modalProductImage.onerror = () => {
        modalProductImage.src = 'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400"><rect fill="%23e8eaed" width="400" height="400"/><text x="50%" y="50%" font-family="Arial" font-size="18" fill="%235f6368" text-anchor="middle" dy=".3em">Image Not Available</text></svg>';
    };
    
    // Set taxonomy
    modalTaxonomyList.innerHTML = '';
    
    const taxonomyEntries = Object.entries(product.taxonomy)
        .filter(([key, value]) => value && value !== 'null')
        .map(([key, value]) => {
            const label = key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
            return { label, value };
        });
    
    if (taxonomyEntries.length === 0) {
        modalTaxonomyList.innerHTML = '<p class="empty-state">No taxonomy data available</p>';
    } else {
        taxonomyEntries.forEach(({ label, value }) => {
            const item = document.createElement('div');
            item.className = 'modal-taxonomy-item';
            item.innerHTML = `
                <div style="font-weight: 600; color: #5f6368;">${label}:</div>
                <div style="color: #2c3e50;">${value}</div>
            `;
            modalTaxonomyList.appendChild(item);
        });
    }
    
    // Show modal
    modal.style.display = 'block';
}

// Modal close handlers
document.querySelector('.modal-close').onclick = function() {
    document.getElementById('productModal').style.display = 'none';
};

window.onclick = function(event) {
    const modal = document.getElementById('productModal');
    if (event.target === modal) {
        modal.style.display = 'none';
    }
};

// Initialize
console.log('Assortment Gap Analysis - Ready');
console.log('API Base URL:', API_BASE_URL);

