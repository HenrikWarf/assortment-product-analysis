// Shared utilities and components across all pages

// API Configuration
const API_BASE_URL = 'http://localhost:5000';

// Initialize navigation on page load
document.addEventListener('DOMContentLoaded', () => {
    initNavigation();
    initModal();
    highlightCurrentPage();
});

// Navigation
function initNavigation() {
    const navHTML = `
        <button id="hamburgerBtn" class="hamburger-btn" aria-label="Toggle navigation">
            <span></span>
            <span></span>
            <span></span>
        </button>
        <nav id="sidebar" class="sidebar">
            <div class="sidebar-header">
                <h2>Assortment Gap Analysis</h2>
                <button id="closeSidebarBtn" class="close-sidebar-btn" aria-label="Close sidebar">&times;</button>
            </div>
            <ul class="sidebar-menu">
                <li><a href="index.html" data-page="index.html">Home</a></li>
                <li><a href="search.html" data-page="search.html">Search</a></li>
                <li><a href="gap-analysis.html" data-page="gap-analysis.html">Gap Analysis</a></li>
                <li><a href="info.html" data-page="info.html">Information</a></li>
            </ul>
        </nav>
        <div id="sidebarOverlay" class="sidebar-overlay"></div>
    `;
    
    document.body.insertAdjacentHTML('afterbegin', navHTML);
    
    // Event listeners
    document.getElementById('hamburgerBtn').addEventListener('click', openSidebar);
    document.getElementById('closeSidebarBtn').addEventListener('click', closeSidebar);
    document.getElementById('sidebarOverlay').addEventListener('click', closeSidebar);
    
    // Close sidebar when clicking a link
    document.querySelectorAll('.sidebar-menu a').forEach(link => {
        link.addEventListener('click', closeSidebar);
    });
}

function openSidebar() {
    document.getElementById('sidebar').classList.add('open');
    document.getElementById('sidebarOverlay').classList.add('active');
    document.body.style.overflow = 'hidden';
}

function closeSidebar() {
    document.getElementById('sidebar').classList.remove('open');
    document.getElementById('sidebarOverlay').classList.remove('active');
    document.body.style.overflow = '';
}

function highlightCurrentPage() {
    const currentPage = window.location.pathname.split('/').pop() || 'index.html';
    const links = document.querySelectorAll('.sidebar-menu a');
    
    links.forEach(link => {
        const linkPage = link.getAttribute('data-page');
        if (linkPage === currentPage) {
            link.classList.add('active');
        }
    });
}

// Modal for product details
function initModal() {
    // Modal HTML is in each page, but we initialize the close functionality here
    const modal = document.getElementById('productModal');
    if (!modal) return;
    
    const closeBtn = modal.querySelector('.modal-close');
    
    if (closeBtn) {
        closeBtn.addEventListener('click', closeProductModal);
    }
    
    window.addEventListener('click', (e) => {
        if (e.target === modal) {
            closeProductModal();
        }
    });
    
    // ESC key to close
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            closeProductModal();
        }
    });
}

function showProductModal(product) {
    const modal = document.getElementById('productModal');
    if (!modal) return;
    
    const modalProductId = document.getElementById('modalProductId');
    const modalSimilarityBadge = document.getElementById('modalSimilarityBadge');
    const modalProductImage = document.getElementById('modalProductImage');
    const modalTaxonomyList = document.getElementById('modalTaxonomyList');
    
    // Set product ID
    modalProductId.textContent = product.product_id;
    
    // Set similarity/match score if available
    if (product.similarity_score !== undefined) {
        const scorePercent = Math.round(product.similarity_score * 100);
        modalSimilarityBadge.textContent = `${scorePercent}% Similar`;
        modalSimilarityBadge.style.display = 'inline-block';
    } else if (product.match_percentage !== undefined) {
        modalSimilarityBadge.textContent = `${product.match_percentage}% Match`;
        modalSimilarityBadge.style.display = 'inline-block';
    } else {
        modalSimilarityBadge.style.display = 'none';
    }
    
    // Set image
    modalProductImage.src = product.image_url || product.gcs_uri;
    modalProductImage.onerror = function() {
        this.src = 'data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 width=%22400%22 height=%22400%22><rect fill=%22%23e8eaed%22 width=%22400%22 height=%22400%22/><text x=%2250%%22 y=%2250%%22 font-family=%22Arial%22 font-size=%2216%22 fill=%22%235f6368%22 text-anchor=%22middle%22 dy=%22.3em%22>No Image Available</text></svg>';
    };
    
    // Set taxonomy
    modalTaxonomyList.innerHTML = '';
    const taxonomyEntries = Object.entries(product.taxonomy || {})
        .filter(([key, value]) => value && value !== 'null')
        .map(([key, value]) => {
            // Clean label formatting without colon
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
                <div>${label}</div>
                <div>${value}</div>
            `;
            modalTaxonomyList.appendChild(item);
        });
    }
    
    // Show modal
    modal.style.display = 'block';
    document.body.style.overflow = 'hidden';
}

function closeProductModal() {
    const modal = document.getElementById('productModal');
    if (modal) {
        modal.style.display = 'none';
        document.body.style.overflow = '';
    }
}

// Utility: Convert GCS URI to proxy URL
function convertGcsUriToUrl(gcsUri) {
    if (!gcsUri || !gcsUri.startsWith('gs://')) {
        return null;
    }
    const path = gcsUri.substring(5); // Remove 'gs://'
    return `/api/image/${path}`;
}

// Utility: Create product card HTML
function createProductCard(product) {
    const card = document.createElement('div');
    card.className = 'product-card';
    
    // Get tags for display
    const tags = [];
    if (product.taxonomy) {
        if (product.taxonomy.garment_upper_body) tags.push(product.taxonomy.garment_upper_body);
        if (product.taxonomy.garment_lower_body) tags.push(product.taxonomy.garment_lower_body);
        if (product.taxonomy.shoes) tags.push(product.taxonomy.shoes);
        if (product.taxonomy.colour) tags.push(product.taxonomy.colour);
    }
    const tagsHtml = tags.slice(0, 3).map(tag => `<span class="product-tag">${tag}</span>`).join('');
    
    // Similarity score badge
    let scoreHtml = '';
    if (product.similarity_score !== undefined) {
        const scorePercent = Math.round(product.similarity_score * 100);
        scoreHtml = `<div class="similarity-badge">${scorePercent}% Similar</div>`;
    } else if (product.match_percentage !== undefined) {
        scoreHtml = `<div class="similarity-badge">${product.match_percentage}% Match</div>`;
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
    
    card.addEventListener('click', () => showProductModal(product));
    
    return card;
}

// Utility: Display product grid
function displayProductGrid(products, containerId) {
    const container = document.getElementById(containerId);
    if (!container) return;
    
    container.innerHTML = '';
    
    if (!products || products.length === 0) {
        container.innerHTML = '<p class="empty-state">No products found</p>';
        return;
    }
    
    products.forEach(product => {
        const card = createProductCard(product);
        container.appendChild(card);
    });
}

