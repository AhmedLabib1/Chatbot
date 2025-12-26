async function sendMessage() {
    const userInput = document.getElementById('user-input').value;
    if (!userInput.trim()) return;

    const chatBox = document.getElementById('chat-box');
    const loading = document.getElementById('loading');

    // Display user message
    const userMessage = document.createElement('div');
    userMessage.className = 'message user-message';
    userMessage.innerHTML = `
        <div class="message-content">${userInput}</div>
        <i class="fas fa-user"></i>
    `;
    chatBox.appendChild(userMessage);
    chatBox.scrollTop = chatBox.scrollHeight;

    // Clear input and show loading
    document.getElementById('user-input').value = '';
    loading.classList.remove('hidden');

    // Send request to API
    try {
        const response = await fetch('/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_input: userInput })
        });
        const data = await response.json();

        // Display bot response
        const botMessage = document.createElement('div');
        botMessage.className = 'message bot-message';
        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';
        contentDiv.innerHTML = data.response;
        if (contentDiv.innerHTML === data.response) {
            console.warn('HTML rendering failed, using plain text:', data.response);
            contentDiv.textContent = data.response;
        }
        botMessage.innerHTML = `
            <i class="fas fa-robot"></i>
        `;
        botMessage.appendChild(contentDiv);
        chatBox.appendChild(botMessage);
        chatBox.scrollTop = chatBox.scrollHeight;
    } catch (error) {
        console.error('Error:', error);
        const errorMessage = document.createElement('div');
        errorMessage.className = 'message bot-message';
        errorMessage.innerHTML = `
            <i class="fas fa-robot"></i>
            <div class="message-content">Sorry, something went wrong!</div>
        `;
        chatBox.appendChild(errorMessage);
        chatBox.scrollTop = chatBox.scrollHeight;
    } finally {
        loading.classList.add('hidden');
    }
}

// Handle PDF upload
document.getElementById('pdf-upload').addEventListener('change', async function(event) {
    const file = event.target.files[0];
    if (!file) return;

    const chatBox = document.getElementById('chat-box');
    const loading = document.getElementById('loading');

    // Display user message indicating PDF upload
    const userMessage = document.createElement('div');
    userMessage.className = 'message user-message';
    userMessage.innerHTML = `
        <div class="message-content">Uploaded PDF: ${file.name}</div>
        <i class="fas fa-user"></i>
    `;
    chatBox.appendChild(userMessage);
    chatBox.scrollTop = chatBox.scrollHeight;

    // Show loading
    loading.classList.remove('hidden');

    // Send PDF to API
    try {
        const formData = new FormData();
        formData.append('file', file);
        const response = await fetch('/upload-pdf', {
            method: 'POST',
            body: formData
        });
        const data = await response.json();

        // Display bot response
        const botMessage = document.createElement('div');
        botMessage.className = 'message bot-message';
        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';
        contentDiv.innerHTML = data.response;
        if (contentDiv.innerHTML === data.response) {
            console.warn('HTML rendering failed, using plain text:', data.response);
            contentDiv.textContent = data.response;
        }
        botMessage.innerHTML = `
            <i class="fas fa-robot"></i>
        `;
        botMessage.appendChild(contentDiv);
        chatBox.appendChild(botMessage);
        chatBox.scrollTop = chatBox.scrollHeight;
    } catch (error) {
        console.error('Error:', error);
        const errorMessage = document.createElement('div');
        errorMessage.className = 'message bot-message';
        errorMessage.innerHTML = `
            <i class="fas fa-robot"></i>
            <div class="message-content">Sorry, something went wrong while processing the PDF!</div>
        `;
        chatBox.appendChild(errorMessage);
        chatBox.scrollTop = chatBox.scrollHeight;
    } finally {
        loading.classList.add('hidden');
        event.target.value = ''; // Clear file input
    }
});

// Clear chat
document.getElementById('clear-chat').addEventListener('click', () => {
    const chatBox = document.getElementById('chat-box');
    chatBox.innerHTML = '';
});

// Theme toggle
document.getElementById('theme-toggle').addEventListener('click', () => {
    document.body.classList.toggle('dark');
    const icon = document.getElementById('theme-toggle').querySelector('i');
    icon.classList.toggle('fa-moon');
    icon.classList.toggle('fa-sun');
});

// Allow sending message with Enter key
document.getElementById('user-input').addEventListener('keypress', function(event) {
    if (event.key === 'Enter') {
        sendMessage();
    }
});