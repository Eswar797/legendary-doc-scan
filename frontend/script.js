// API Configuration
const API_BASE_URL = 'http://localhost:8000';

// State
let selectedFile = null;
let chatHistory = [];

// DOM Elements
const fileInput = document.getElementById('file-input');
const uploadBtn = document.getElementById('upload-btn');
const clearBtn = document.getElementById('clear-btn');
const questionInput = document.getElementById('question-input');
const askBtn = document.getElementById('ask-btn');
const uploadStatus = document.getElementById('upload-status');
const chatHistoryDiv = document.getElementById('chat-history');
const answerContainer = document.getElementById('answer-container');

// File selection handler
fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
        const fileType = file.name.split('.').pop().toLowerCase();
        if (fileType === 'pdf' || fileType === 'txt') {
            selectedFile = file;
            showStatus('File selected: ' + file.name, 'success');
        } else {
            alert('Please upload a PDF or TXT file');
            e.target.value = '';
            selectedFile = null;
        }
    }
});

// Upload button handler
uploadBtn.addEventListener('click', async () => {
    if (!selectedFile) {
        alert('Please select a file first');
        return;
    }

    uploadBtn.disabled = true;
    uploadBtn.textContent = 'Processing...';
    showStatus('Uploading...', 'success');

    const formData = new FormData();
    formData.append('file', selectedFile);

    try {
        const response = await fetch(`${API_BASE_URL}/upload`, {
            method: 'POST',
            body: formData,
        });

        const data = await response.json();

        if (response.ok) {
            showStatus('✓ ' + data.message, 'success');
            selectedFile = null;
            fileInput.value = '';
        } else {
            showStatus('✗ Error: ' + (data.detail || 'Upload failed'), 'error');
        }
    } catch (error) {
        showStatus('✗ Error: ' + error.message, 'error');
    } finally {
        uploadBtn.disabled = false;
        uploadBtn.textContent = 'Upload & Process';
    }
});

// Ask button handler
askBtn.addEventListener('click', handleQuery);

// Enter key handler for question input
questionInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
        handleQuery();
    }
});

// Query handler
async function handleQuery() {
    const question = questionInput.value.trim();
    
    if (!question) {
        alert('Please enter a question');
        return;
    }

    askBtn.disabled = true;
    questionInput.disabled = true;
    askBtn.textContent = 'Thinking...';

    try {
        const response = await fetch(`${API_BASE_URL}/query`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ question: question }),
        });

        const data = await response.json();

        if (response.ok) {
            // Add to chat history
            const chatItem = {
                question: question,
                answer: data.answer,
                timestamp: new Date().toLocaleTimeString(),
            };
            chatHistory.push(chatItem);

            // Update UI
            displayChatHistory();
            questionInput.value = '';
            hideAnswer();
        } else {
            alert('Error: ' + (data.detail || 'Query failed'));
        }
    } catch (error) {
        alert('Error: ' + error.message);
    } finally {
        askBtn.disabled = false;
        questionInput.disabled = false;
        askBtn.textContent = 'Ask';
    }
}

// Clear button handler
clearBtn.addEventListener('click', async () => {
    try {
        const response = await fetch(`${API_BASE_URL}/clear`, {
            method: 'POST',
        });

        const data = await response.json();

        if (response.ok) {
            chatHistory = [];
            displayChatHistory();
            hideAnswer();
            showStatus('Documents cleared', 'success');
            alert('All documents cleared successfully');
        } else {
            alert('Error: ' + (data.detail || 'Clear failed'));
        }
    } catch (error) {
        alert('Error: ' + error.message);
    }
});

// Display chat history
function displayChatHistory() {
    if (chatHistory.length === 0) {
        chatHistoryDiv.innerHTML = '';
        return;
    }

    let html = '<h3>Chat History</h3>';
    chatHistory.forEach((chat, index) => {
        html += `
            <div class="chat-item">
                <div class="chat-question">
                    <strong>Q:</strong> ${escapeHtml(chat.question)}
                </div>
                <div class="chat-answer">
                    <strong>A:</strong> ${escapeHtml(chat.answer)}
                </div>
                <div class="chat-timestamp">${chat.timestamp}</div>
            </div>
        `;
    });
    chatHistoryDiv.innerHTML = html;
}

// Show answer (for single answer display)
function showAnswer(answer) {
    answerContainer.innerHTML = `
        <h3>Answer</h3>
        <div class="answer-text">${escapeHtml(answer)}</div>
    `;
    answerContainer.classList.add('show');
}

// Hide answer
function hideAnswer() {
    answerContainer.classList.remove('show');
}

// Show status message
function showStatus(message, type) {
    uploadStatus.textContent = message;
    uploadStatus.className = `status ${type} show`;
    
    // Auto-hide success messages after 5 seconds
    if (type === 'success') {
        setTimeout(() => {
            uploadStatus.classList.remove('show');
        }, 5000);
    }
}

// Escape HTML to prevent XSS
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

