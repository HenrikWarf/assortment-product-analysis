// Search page logic

// DOM Elements
const searchInput = document.getElementById('searchInput');
const searchBtn = document.getElementById('searchBtn');
const loadingIndicator = document.getElementById('loadingIndicator');
const resultsSection = document.getElementById('resultsSection');
const searchResults = document.getElementById('searchResults');
const resultCount = document.getElementById('resultCount');

// Event Listeners
searchBtn.addEventListener('click', performSearch);
searchInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
        performSearch();
    }
});

// Example buttons - populate search bar only
document.querySelectorAll('.example-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        searchInput.value = btn.dataset.query;
        searchInput.focus();
    });
});

// Perform search
async function performSearch() {
    const query = searchInput.value.trim();
    
    if (!query) {
        alert('Please enter a search query');
        return;
    }
    
    // Show loading
    resultsSection.classList.add('hidden');
    loadingIndicator.classList.remove('hidden');
    
    try {
        const response = await fetch(`${API_BASE_URL}/api/search`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ query: query })
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        
        // Display results
        displaySearchResults(data.products || []);
        
    } catch (error) {
        console.error('Error searching products:', error);
        alert('Failed to search products. Please try again.\n\nError: ' + error.message);
    } finally {
        loadingIndicator.classList.add('hidden');
    }
}

function displaySearchResults(products) {
    resultsSection.classList.remove('hidden');
    resultCount.textContent = products.length;
    
    // Use shared utility to display product grid
    displayProductGrid(products, 'searchResults');
    
    // Don't scroll - let user see results in place
}

