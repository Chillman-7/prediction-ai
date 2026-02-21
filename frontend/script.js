/* ========================================
   JavaScript - Claim Prediction Form Logic
   ======================================== */

const API_URL = 'http://127.0.0.1:8000';

// DOM Elements
const claimForm = document.getElementById('claimForm');
const loadingDiv = document.getElementById('loading');
const resultsDiv = document.getElementById('results');
const extractedDataDiv = document.getElementById('extractedData');
const rulesListUl = document.getElementById('rulesList');
const predictionCard = document.getElementById('predictionCard');
const predictionStatus = document.getElementById('predictionStatus');
const confidenceFill = document.getElementById('confidenceFill');
const confidenceValue = document.getElementById('confidenceValue');

// Form submission handler
claimForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    await submitClaim();
});

/**
 * Submit claim data to backend API
 */
async function submitClaim() {
    // Hide previous results and show loading
    resultsDiv.classList.add('hidden');
    loadingDiv.classList.remove('hidden');

    try {
        // Collect form data
        const formData = new FormData(claimForm);
        const data = Object.fromEntries(formData);

        // Convert numeric fields
        data.claim_amount = parseFloat(data.claim_amount) || 0;
        data.claimant_age = parseInt(data.claimant_age) || null;

        // Parse additional info if provided
        if (data.additional_info && data.additional_info.trim()) {
            try {
                data.additional_info = JSON.parse(data.additional_info);
            } catch (e) {
                data.additional_info = { notes: data.additional_info };
            }
        } else {
            data.additional_info = null;
        }

        console.log('Sending data:', data);

        // Send to backend
        const response = await fetch(`${API_URL}/predict`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(data),
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || 'Failed to get prediction');
        }

        const result = await response.json();
        console.log('Prediction result:', result);

        // Display results
        displayResults(result);

    } catch (error) {
        console.error('Error:', error);
        alert(`Error: ${error.message}`);
    } finally {
        loadingDiv.classList.add('hidden');
    }
}

/**
 * Display prediction results
 */
function displayResults(result) {
    // Scroll to results
    resultsDiv.classList.remove('hidden');
    resultsDiv.scrollIntoView({ behavior: 'smooth' });

    // Update prediction status
    const prediction = result.prediction.toLowerCase();
    predictionStatus.textContent = prediction.toUpperCase();
    predictionStatus.className = `prediction-status ${prediction}`;

    // Update card border
    predictionCard.className = `result-card ${prediction}`;

    // Update confidence
    const confidence = Math.round((result.confidence || 0) * 100);
    confidenceFill.style.width = `${confidence}%`;
    confidenceValue.textContent = `${confidence}%`;

    // Display extracted information
    displayExtractedInfo(result.extracted_info);

    // Display rules applied
    displayRulesApplied(result.rules_applied);
}

/**
 * Display extracted information in grid format
 */
function displayExtractedInfo(extractedInfo) {
    extractedDataDiv.innerHTML = '';

    const keyMapping = {
        'policy_number': 'Policy Number',
        'policy_active': 'Policy Status',
        'claim_amount': 'Claim Amount',
        'claimant_age': 'Claimant Age',
        'incident_type': 'Incident Type',
        'incident_severity': 'Incident Severity',
        'incident_date': 'Incident Date',
        'recommended_action': 'Recommended Action',
        'reasoning': 'Reasoning',
    };

    for (const [key, label] of Object.entries(keyMapping)) {
        if (key in extractedInfo) {
            const value = extractedInfo[key];
            if (value !== null && value !== undefined && value !== '') {
                const displayValue = formatValue(key, value);
                const infoItem = document.createElement('div');
                infoItem.className = 'info-item';
                infoItem.innerHTML = `
                    <label>${label}</label>
                    <value>${displayValue}</value>
                `;
                extractedDataDiv.appendChild(infoItem);
            }
        }
    }
}

/**
 * Format displayed values
 */
function formatValue(key, value) {
    if (typeof value === 'boolean') {
        return value ? '✓ Yes' : '✗ No';
    }
    if (key === 'claim_amount') {
        return `£${parseFloat(value).toFixed(2)}`;
    }
    if (key === 'policy_active') {
        return value ? 'Active' : 'Inactive';
    }
    return String(value);
}

/**
 * Display rules applied
 */
function displayRulesApplied(rules) {
    rulesListUl.innerHTML = '';
    if (!rules || rules.length === 0) {
        rulesListUl.innerHTML = '<li>No specific rules applied</li>';
        return;
    }

    rules.forEach((rule) => {
        const li = document.createElement('li');
        li.textContent = formatRuleName(rule);
        rulesListUl.appendChild(li);
    });
}

/**
 * Format rule names for display
 */
function formatRuleName(rule) {
    const ruleMap = {
        'policy_inactive_deny': 'Policy is inactive - Claim denied',
        'large_claim_review': 'Large claim amount - Requires manual review',
        'minor_involved_deny': 'Minor involved in incident - Claim denied',
        'high_risk_incident_review': 'High-risk incident type - Requires manual review',
        'model_recommended_approve': 'Model analysis supports approval',
        'default_review': 'Standard review process applied',
    };

    return ruleMap[rule] || rule.replace(/_/g, ' ');
}

/**
 * Reset form and clear results
 */
function resetForm() {
    claimForm.reset();
    resultsDiv.classList.add('hidden');
    extractedDataDiv.innerHTML = '';
    rulesListUl.innerHTML = '';
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

/**
 * Test connection to backend
 */
async function testConnection() {
    try {
        const response = await fetch(`${API_URL}/health`);
        const data = await response.json();
        console.log('Backend connection status:', data);
        return data.status === 'ok';
    } catch (error) {
        console.error('Backend connection failed:', error);
        return false;
    }
}

// Test connection on page load
window.addEventListener('load', async () => {
    const isConnected = await testConnection();
    if (!isConnected) {
        console.warn('⚠️  Backend server may not be running at ' + API_URL);
    }
});
