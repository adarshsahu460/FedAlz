/**
 * QuantumFed - Main Application JavaScript
 * Privacy-Preserving Federated Learning for Medical Imaging
 */

// ==============================================
// Configuration
// ==============================================
const CONFIG = {
    API_BASE_URL: 'http://localhost:8001',  // Hospital service URL
    FEDERATED_SERVER_URL: 'http://localhost:8000',  // Central server URL
    STATUS_CHECK_INTERVAL: 2000,  // ms
    MAX_FILE_SIZE: 100 * 1024 * 1024,  // 100MB
    ALLOWED_EXTENSIONS: ['.nii', '.nii.gz', '.dcm', '.png', '.jpg', '.jpeg']
};

// ==============================================
// State Management
// ==============================================
const AppState = {
    isProcessing: false,
    currentFile: null,
    processingId: null,
    serverStatus: {
        hospital: 'unknown',
        federated: 'unknown'
    }
};

// ==============================================
// Utility Functions
// ==============================================
function formatBytes(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function formatLatentVector(vector) {
    if (!Array.isArray(vector)) return 'N/A';
    return '[' + vector.map(v => v.toFixed(4)).join(', ') + ']';
}

function getFileExtension(filename) {
    const lower = filename.toLowerCase();
    if (lower.endsWith('.nii.gz')) return '.nii.gz';
    return '.' + lower.split('.').pop();
}

function isValidFile(file) {
    const ext = getFileExtension(file.name);
    return CONFIG.ALLOWED_EXTENSIONS.includes(ext) && file.size <= CONFIG.MAX_FILE_SIZE;
}

function showMessage(type, message, duration = 5000) {
    const container = document.getElementById('messageContainer');
    if (!container) return;
    
    const div = document.createElement('div');
    div.className = `${type}-message`;
    div.innerHTML = `<i class="fas fa-${type === 'error' ? 'exclamation-circle' : 'check-circle'}"></i> ${message}`;
    container.appendChild(div);
    
    setTimeout(() => div.remove(), duration);
}

// ==============================================
// API Functions
// ==============================================
async function checkServerStatus() {
    try {
        const response = await fetch(`${CONFIG.API_BASE_URL}/health`, {
            method: 'GET',
            timeout: 3000
        });
        AppState.serverStatus.hospital = response.ok ? 'online' : 'offline';
    } catch {
        AppState.serverStatus.hospital = 'offline';
    }
    
    try {
        const response = await fetch(`${CONFIG.FEDERATED_SERVER_URL}/health`, {
            method: 'GET',
            timeout: 3000
        });
        AppState.serverStatus.federated = response.ok ? 'online' : 'offline';
    } catch {
        AppState.serverStatus.federated = 'offline';
    }
    
    updateStatusIndicators();
}

function updateStatusIndicators() {
    const hospitalStatus = document.getElementById('hospitalStatus');
    const federatedStatus = document.getElementById('federatedStatus');
    
    if (hospitalStatus) {
        const isOnline = AppState.serverStatus.hospital === 'online';
        hospitalStatus.innerHTML = `
            <i class="fas fa-circle" style="color: ${isOnline ? '#22c55e' : '#ef4444'}"></i>
            Hospital Service: ${isOnline ? 'Online' : 'Offline'}
        `;
    }
    
    if (federatedStatus) {
        const isOnline = AppState.serverStatus.federated === 'online';
        federatedStatus.innerHTML = `
            <i class="fas fa-circle" style="color: ${isOnline ? '#22c55e' : '#ef4444'}"></i>
            Federated Server: ${isOnline ? 'Online' : 'Offline'}
        `;
    }
}

async function uploadMRI(formData) {
    const response = await fetch(`${CONFIG.API_BASE_URL}/api/upload`, {
        method: 'POST',
        body: formData
    });
    
    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Upload failed');
    }
    
    return response.json();
}

async function checkProcessingStatus(processingId) {
    const response = await fetch(`${CONFIG.API_BASE_URL}/api/status/${processingId}`);
    
    if (!response.ok) {
        throw new Error('Failed to check status');
    }
    
    return response.json();
}

async function runDemo(numSamples) {
    const response = await fetch(`${CONFIG.API_BASE_URL}/api/demo`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ num_samples: numSamples })
    });
    
    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Demo failed');
    }
    
    return response.json();
}

// ==============================================
// File Upload Handling
// ==============================================
function initFileUpload() {
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('fileInput');
    
    if (!dropZone || !fileInput) return;
    
    // Drag and drop events
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, preventDefaults, false);
    });
    
    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }
    
    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => {
            dropZone.classList.add('dragover');
        });
    });
    
    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => {
            dropZone.classList.remove('dragover');
        });
    });
    
    dropZone.addEventListener('drop', handleDrop);
    fileInput.addEventListener('change', handleFileSelect);
}

function handleDrop(e) {
    const files = e.dataTransfer.files;
    if (files.length > 0) {
        handleFile(files[0]);
    }
}

function handleFileSelect(e) {
    const files = e.target.files;
    if (files.length > 0) {
        handleFile(files[0]);
    }
}

function handleFile(file) {
    if (!isValidFile(file)) {
        showMessage('error', 'Invalid file. Please upload a valid MRI file (NIfTI, DICOM, or image) under 100MB.');
        return;
    }
    
    AppState.currentFile = file;
    updateFileDisplay(file);
}

function updateFileDisplay(file) {
    const dropContent = document.querySelector('.drop-content');
    const selectedFile = document.querySelector('.selected-file');
    
    if (dropContent) dropContent.classList.add('hidden');
    if (selectedFile) {
        selectedFile.classList.remove('hidden');
        const filename = selectedFile.querySelector('.filename');
        const filesize = selectedFile.querySelector('.filesize');
        if (filename) filename.textContent = file.name;
        if (filesize) filesize.textContent = formatBytes(file.size);
    }
}

function removeFile() {
    AppState.currentFile = null;
    const dropContent = document.querySelector('.drop-content');
    const selectedFile = document.querySelector('.selected-file');
    const fileInput = document.getElementById('fileInput');
    
    if (dropContent) dropContent.classList.remove('hidden');
    if (selectedFile) selectedFile.classList.add('hidden');
    if (fileInput) fileInput.value = '';
}

// ==============================================
// Upload Form Handling
// ==============================================
function initUploadForm() {
    const form = document.getElementById('uploadForm');
    if (!form) return;
    
    form.addEventListener('submit', handleUploadSubmit);
}

async function handleUploadSubmit(e) {
    e.preventDefault();
    
    if (!AppState.currentFile) {
        showMessage('error', 'Please select a file first.');
        return;
    }
    
    if (AppState.isProcessing) {
        showMessage('error', 'Processing already in progress.');
        return;
    }
    
    const formData = new FormData();
    formData.append('file', AppState.currentFile);
    formData.append('patient_id', document.getElementById('patientId')?.value || 'anonymous');
    formData.append('data_type', document.querySelector('input[name="dataType"]:checked')?.value || 'mri');
    formData.append('auto_upload', document.getElementById('autoUpload')?.checked || false);
    
    AppState.isProcessing = true;
    showProcessingStatus();
    
    try {
        const result = await uploadMRI(formData);
        AppState.processingId = result.processing_id;
        pollProcessingStatus();
    } catch (error) {
        AppState.isProcessing = false;
        hideProcessingStatus();
        showMessage('error', error.message);
    }
}

function showProcessingStatus() {
    const statusSection = document.getElementById('processingStatus');
    if (statusSection) statusSection.classList.remove('hidden');
    updateProcessingStep('preprocessing');
}

function hideProcessingStatus() {
    const statusSection = document.getElementById('processingStatus');
    if (statusSection) statusSection.classList.add('hidden');
}

function updateProcessingStep(currentStep) {
    const steps = ['preprocessing', 'autoencoder', 'pca', 'upload'];
    const stepIndex = steps.indexOf(currentStep);
    const progressFill = document.querySelector('.progress-fill');
    
    if (progressFill) {
        const progress = ((stepIndex + 1) / steps.length) * 100;
        progressFill.style.width = `${progress}%`;
    }
    
    steps.forEach((step, index) => {
        const stepEl = document.getElementById(`step-${step}`);
        if (stepEl) {
            stepEl.classList.remove('active', 'complete');
            if (index < stepIndex) {
                stepEl.classList.add('complete');
            } else if (index === stepIndex) {
                stepEl.classList.add('active');
            }
        }
    });
}

async function pollProcessingStatus() {
    if (!AppState.processingId || !AppState.isProcessing) return;
    
    try {
        const status = await checkProcessingStatus(AppState.processingId);
        updateProcessingStep(status.current_step);
        
        if (status.status === 'completed') {
            AppState.isProcessing = false;
            showResults(status.result);
        } else if (status.status === 'failed') {
            AppState.isProcessing = false;
            hideProcessingStatus();
            showMessage('error', status.error || 'Processing failed');
        } else {
            setTimeout(pollProcessingStatus, CONFIG.STATUS_CHECK_INTERVAL);
        }
    } catch (error) {
        setTimeout(pollProcessingStatus, CONFIG.STATUS_CHECK_INTERVAL);
    }
}

function showResults(result) {
    hideProcessingStatus();
    
    const resultSection = document.getElementById('resultSection');
    if (!resultSection) return;
    
    resultSection.classList.remove('hidden');
    
    // Update result values
    const patientHash = document.getElementById('resultPatientHash');
    const vectorDim = document.getElementById('resultVectorDim');
    const latentVector = document.getElementById('resultLatentVector');
    
    if (patientHash) patientHash.textContent = result.patient_hash || 'N/A';
    if (vectorDim) vectorDim.textContent = result.dimension || '8';
    if (latentVector) latentVector.textContent = formatLatentVector(result.latent_vector);
    
    showMessage('success', 'MRI processed successfully! Only the 8D latent vector was shared.');
}

// ==============================================
// Demo Mode
// ==============================================
function initDemo() {
    const demoBtn = document.getElementById('runDemoBtn');
    if (!demoBtn) return;
    
    demoBtn.addEventListener('click', handleRunDemo);
}

async function handleRunDemo() {
    const numSamples = parseInt(document.getElementById('demoSamples')?.value || 5);
    const btn = document.getElementById('runDemoBtn');
    
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';
    }
    
    try {
        const results = await runDemo(numSamples);
        showDemoResults(results);
    } catch (error) {
        showMessage('error', error.message);
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '<i class="fas fa-play"></i> Run Demo';
        }
    }
}

function showDemoResults(results) {
    const demoResults = document.getElementById('demoResults');
    if (!demoResults) return;
    
    demoResults.classList.remove('hidden');
    
    const summary = document.getElementById('demoSummary');
    const tableBody = document.getElementById('demoTableBody');
    
    if (summary) {
        summary.innerHTML = `
            <strong>Processed ${results.length} simulated MRI scans</strong>
            <p>Each scan was processed locally and only 8D latent vectors were generated.</p>
        `;
    }
    
    if (tableBody) {
        tableBody.innerHTML = results.map((result, index) => `
            <tr>
                <td>${index + 1}</td>
                <td><code>${result.patient_hash?.substring(0, 16)}...</code></td>
                <td>${result.dimension || 8}</td>
                <td><code>${formatLatentVector(result.latent_vector)}</code></td>
            </tr>
        `).join('');
    }
}

// ==============================================
// Privacy Modal
// ==============================================
function initPrivacyModal() {
    const learnMoreBtn = document.getElementById('learnMoreBtn');
    const modal = document.getElementById('privacyModal');
    const closeBtn = document.querySelector('.close-modal');
    
    if (learnMoreBtn && modal) {
        learnMoreBtn.addEventListener('click', () => {
            modal.classList.remove('hidden');
        });
    }
    
    if (closeBtn && modal) {
        closeBtn.addEventListener('click', () => {
            modal.classList.add('hidden');
        });
    }
    
    if (modal) {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                modal.classList.add('hidden');
            }
        });
    }
}

// ==============================================
// Auth Forms
// ==============================================
function initAuthForms() {
    const loginForm = document.getElementById('loginForm');
    const registerForm = document.getElementById('registerForm');
    
    if (loginForm) {
        loginForm.addEventListener('submit', handleLogin);
    }
    
    if (registerForm) {
        registerForm.addEventListener('submit', handleRegister);
    }
}

async function handleLogin(e) {
    e.preventDefault();
    
    const email = document.getElementById('email')?.value;
    const password = document.getElementById('password')?.value;
    
    try {
        const response = await fetch(`${CONFIG.FEDERATED_SERVER_URL}/api/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: new URLSearchParams({ username: email, password })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Login failed');
        }
        
        const data = await response.json();
        localStorage.setItem('access_token', data.access_token);
        localStorage.setItem('refresh_token', data.refresh_token);
        
        window.location.href = '/dashboard';
    } catch (error) {
        showMessage('error', error.message);
    }
}

async function handleRegister(e) {
    e.preventDefault();
    
    const hospitalName = document.getElementById('hospitalName')?.value;
    const email = document.getElementById('email')?.value;
    const password = document.getElementById('password')?.value;
    const confirmPassword = document.getElementById('confirmPassword')?.value;
    
    if (password !== confirmPassword) {
        showMessage('error', 'Passwords do not match');
        return;
    }
    
    try {
        const response = await fetch(`${CONFIG.FEDERATED_SERVER_URL}/api/auth/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                name: hospitalName,
                email: email,
                password: password
            })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Registration failed');
        }
        
        showMessage('success', 'Registration successful! Please log in.');
        setTimeout(() => {
            window.location.href = '/login';
        }, 2000);
    } catch (error) {
        showMessage('error', error.message);
    }
}

// ==============================================
// Dashboard Stats
// ==============================================
async function loadDashboardStats() {
    const vectorsProcessed = document.getElementById('vectorsProcessed');
    const vectorsShared = document.getElementById('vectorsShared');
    const privacyScore = document.getElementById('privacyScore');
    
    // These would normally come from an API call
    // For demo purposes, using placeholder values
    if (vectorsProcessed) vectorsProcessed.textContent = '0';
    if (vectorsShared) vectorsShared.textContent = '0';
    if (privacyScore) privacyScore.textContent = '100%';
}

// ==============================================
// Initialization
// ==============================================
document.addEventListener('DOMContentLoaded', () => {
    // Check server status
    checkServerStatus();
    setInterval(checkServerStatus, 30000);
    
    // Initialize components based on page
    initFileUpload();
    initUploadForm();
    initDemo();
    initPrivacyModal();
    initAuthForms();
    loadDashboardStats();
    
    // Add message container if not exists
    if (!document.getElementById('messageContainer')) {
        const container = document.createElement('div');
        container.id = 'messageContainer';
        container.style.cssText = 'position: fixed; top: 20px; right: 20px; z-index: 9999;';
        document.body.appendChild(container);
    }
});

// ==============================================
// Export for testing
// ==============================================
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        CONFIG,
        AppState,
        formatBytes,
        formatLatentVector,
        isValidFile
    };
}
