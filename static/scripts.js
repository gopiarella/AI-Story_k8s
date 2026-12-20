// Initialize Lucide icons
lucide.createIcons();

// Global variables
let currentStory = null;
let lastFormData = null;
let isLiked = false;
let speechSynthesis = window.speechSynthesis;
let currentUtterance = null;
let isSpeaking = false;
let uploadedFileContent = null;
let uploadedFileDetails = null;

// DOM Elements
const heroSection = document.getElementById('heroSection');
const storyForm = document.getElementById('storyForm');
const storyDisplay = document.getElementById('storyDisplay');
const loadingOverlay = document.getElementById('loadingOverlay');
const sequelForm = document.getElementById('sequelForm');
const chatMessages = document.getElementById('chatMessages');
const chatInput = document.getElementById('chatInput');
const sendBtn = document.getElementById('sendBtn');
const uploadBtn = document.getElementById('uploadBtn');
const chatFileInput = document.getElementById('chatFileInput');
const uploadedFileName = document.getElementById('uploadedFileName');

document.addEventListener('DOMContentLoaded', function () {
    setupEventListeners();
});

function setupEventListeners() {
    // Form submission
    sequelForm.addEventListener('submit', handleFormSubmit);

    // Chat interface listeners
    sendBtn.addEventListener('click', handleChatSend);
    chatInput.addEventListener('keypress', handleChatKeypress);
    uploadBtn.addEventListener('click', () => chatFileInput.click());
    chatFileInput.addEventListener('change', handleChatFileUpload);

    // Story action buttons
    document.getElementById('likeBtn').addEventListener('click', handleLikeToggle);
    document.getElementById('voiceBtn').addEventListener('click', handleVoiceToggle);
    document.getElementById('likeStoryBtn').addEventListener('click', handleStoryLike);
    document.getElementById('dislikeStoryBtn').addEventListener('click', handleStoryDislike);
    document.getElementById('regenerateBtn').addEventListener('click', handleRegenerate);
    document.getElementById('editBtn').addEventListener('click', handleEdit);
}



function displayStory(story) {
    storyForm.classList.add('hidden');
    storyDisplay.classList.remove('hidden');

    document.getElementById('storyTitle').textContent = story.title;
    document.getElementById('storyWordCount').textContent = story.wordCount;
    document.getElementById('readTime').textContent = Math.ceil(story.wordCount / 200);
    document.getElementById('storyGenre').textContent = story.genre;
    document.getElementById('storyContent').textContent = story.content;
    document.getElementById('storyCharacters').textContent = story.characters;

    resetStoryUI();
    document.getElementById('likeQuestion').classList.remove('hidden');
    storyDisplay.scrollIntoView({ behavior: 'smooth' });
}

function resetStoryUI() {
    isLiked = false;
    isSpeaking = false;

    document.getElementById('likeBtn').classList.remove('liked');
    document.getElementById('voiceBtn').classList.remove('speaking');
    document.getElementById('downloadOptions').classList.add('hidden');
    document.getElementById('actionButtons').classList.add('hidden');

    if (speechSynthesis.speaking) {
        speechSynthesis.cancel();
    }
}

function handleLikeToggle() {
    isLiked = !isLiked;
    const likeBtn = document.getElementById('likeBtn');
    likeBtn.classList.toggle('liked', isLiked);
    showToast(isLiked ? 'Added to favorites' : 'Removed from favorites', 'success');
}

function handleVoiceToggle() {
    isSpeaking ? stopNarration() : startNarration();
}

function startNarration() {
    if (!currentStory) return;

    const text = `${currentStory.title}. ${currentStory.content}`;
    currentUtterance = new SpeechSynthesisUtterance(text);

    currentUtterance.rate = 0.8;
    currentUtterance.pitch = 1;
    currentUtterance.volume = 1;

    currentUtterance.onstart = () => {
        isSpeaking = true;
        document.getElementById('voiceBtn').classList.add('speaking');
        showToast('Starting narration', 'success');
    };

    currentUtterance.onend = () => {
        stopNarration();
        showToast('Narration completed', 'success');
    };

    currentUtterance.onerror = () => {
        stopNarration();
        showToast('Narration failed', 'error');
    };

    speechSynthesis.speak(currentUtterance);
}

function stopNarration() {
    if (speechSynthesis.speaking) {
        speechSynthesis.cancel();
    }
    isSpeaking = false;
    document.getElementById('voiceBtn').classList.remove('speaking');
    currentUtterance = null;
}

function handleStoryLike() {
    document.getElementById('likeQuestion').classList.add('hidden');
    document.getElementById('downloadOptions').classList.remove('hidden');
    showToast('Great! Your story is ready for download', 'success');
}

function handleStoryDislike() {
    document.getElementById('likeQuestion').classList.add('hidden');
    document.getElementById('actionButtons').classList.remove('hidden');
    showToast("Let's create a better version!", 'success');
}

async function handleRegenerate() {
    if (!lastFormData) return;

    showLoading();

    try {
        const res = await fetch('/generate-story', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(lastFormData)
        });

        const result = await res.json();
        if (result.success) {
            currentStory = result.story;
            displayStory(currentStory);
            showToast('New version generated!', 'success');
        } else {
            throw new Error(result.error || 'Regeneration failed');
        }
    } catch (err) {
        console.error(err);
        showToast('Failed to regenerate story. Try again.', 'error');
    } finally {
        hideLoading();
    }
}

function handleEdit() {
    storyDisplay.classList.add('hidden');
    storyForm.classList.remove('hidden');
    showHeroSection();
    storyForm.scrollIntoView({ behavior: 'smooth' });
    showToast('Edit your parameters and regenerate', 'success');
}

async function downloadStory(format) {
    if (!currentStory) return;

    try {
        const res = await fetch(`/download/${format}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                title: currentStory.title,
                content: currentStory.content
            })
        });

        if (!res.ok) throw new Error('Download failed');

        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${currentStory.title}.${format}`;
        document.body.appendChild(a);
        a.click();
        URL.revokeObjectURL(url);
        document.body.removeChild(a);
        showToast(`Downloading ${format.toUpperCase()}`, 'success');
    } catch (err) {
        console.error(err);
        showToast('Download failed. Try again.', 'error');
    }
}

function showLoading() {
    loadingOverlay.classList.remove('hidden');
}

function hideLoading() {
    loadingOverlay.classList.add('hidden');
}

function showHeroSection() {
    heroSection.classList.remove('hidden');
}

function hideHeroSection() {
    heroSection.classList.add('hidden');
}

function showToast(message, type = 'success') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;

    const title = document.createElement('div');
    title.className = 'toast-title';
    title.textContent = type === 'success' ? 'Success' : 'Error';

    const description = document.createElement('div');
    description.className = 'toast-description';
    description.textContent = message;

    toast.appendChild(title);
    toast.appendChild(description);

    document.getElementById('toastContainer').appendChild(toast);

    setTimeout(() => {
        toast.style.animation = 'slideOut 0.3s ease forwards';
        setTimeout(() => {
            toast.remove();
        }, 300);
    }, 5000);
}

// Chat functionality
function handleChatKeypress(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        handleChatSend();
    }
}

function handleChatFileUpload(event) {
    const file = event.target.files[0];
    if (!file) return;

    const fileType = file.name.split('.').pop().toLowerCase();

    if (fileType === 'txt' || file.type === 'text/plain') {
        const reader = new FileReader();
        reader.onload = () => {
            uploadedFileContent = reader.result;
            uploadedFileDetails = { name: file.name, type: 'text' };
            uploadedFileName.textContent = file.name;
            uploadedFileName.classList.remove('hidden');
            showToast('Text file uploaded', 'success');
        };
        reader.readAsText(file);
    } else if (fileType === 'pdf' || fileType === 'docx') {
        const formData = new FormData();
        formData.append('file', file);

        showLoading();
        fetch('/upload-file', {
            method: 'POST',
            body: formData
        })
            .then(res => res.json())
            .then(data => {
                hideLoading();
                if (data.success) {
                    uploadedFileContent = data.content;
                    uploadedFileDetails = { name: file.name, type: fileType };
                    uploadedFileName.textContent = file.name;
                    uploadedFileName.classList.remove('hidden');
                    showToast('File uploaded successfully', 'success');
                } else {
                    showToast(data.error || 'Failed to parse file', 'error');
                }
            })
            .catch(err => {
                console.error(err);
                hideLoading();
                showToast('Upload failed. Try again.', 'error');
            });
    } else {
        showToast('Unsupported file format. Use TXT, PDF, or DOCX.', 'error');
    }
}

async function handleChatSend() {
    const userMessage = chatInput.value.trim();
    if (!userMessage) return;

    // Add user message to chat
    addChatMessage(userMessage, 'user');
    chatInput.value = '';
    sendBtn.disabled = true;

    // Prepare request data
    const requestData = {
        userMessage,
        genre: document.getElementById('genre')?.value || 'Epic Adventure',
        characters: document.getElementById('characters')?.value || '',
        numChapters: parseInt(document.getElementById('numChapters')?.value) || 1,
        passagesPerChapter: parseInt(document.getElementById('passagesPerChapter')?.value) || 1,
        wordsPerPassage: parseInt(document.getElementById('wordsPerPassage')?.value) || 500,
        uploadedContent: uploadedFileContent,
        fileDetails: uploadedFileDetails
    };

    try {
        const res = await fetch('/chat-story', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(requestData)
        });

        const result = await res.json();
        if (result.success) {
            addChatMessage(result.response, 'assistant');
            
            // If a story was generated, update the display
            if (result.story) {
                currentStory = result.story;
                displayStory(currentStory);
                showToast('Story generated!', 'success');
            }
        } else {
            throw new Error(result.error || 'Failed to process request');
        }
    } catch (err) {
        console.error(err);
        const errorMessage = err.message || 'Failed to process request.';
        addChatMessage(`Sorry, I couldn't save or process that request: ${errorMessage}`, 'assistant');
        showToast(errorMessage, 'error');
    } finally {
        sendBtn.disabled = false;
    }
}

function addChatMessage(message, type) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `chat-message ${type}-message`;

    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    const avatarIcon = document.createElement('i');
    avatarIcon.setAttribute('data-lucide', type === 'user' ? 'user' : 'bot');
    avatarIcon.className = 'avatar-icon';
    avatar.appendChild(avatarIcon);

    const content = document.createElement('div');
    content.className = 'message-content';
    
    // Handle line breaks in messages
    const paragraphs = message.split('\n\n');
    paragraphs.forEach((para, index) => {
        if (para.trim()) {
            const p = document.createElement('p');
            p.textContent = para.trim();
            content.appendChild(p);
        }
    });

    messageDiv.appendChild(avatar);
    messageDiv.appendChild(content);
    chatMessages.appendChild(messageDiv);

    // Re-initialize Lucide icons for new content
    lucide.createIcons();
    
    // Scroll to bottom
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Update form submit to work with new interface
async function handleFormSubmit(e) {
    e.preventDefault();

    const genre = document.getElementById('genre')?.value;
    const characters = document.getElementById('characters')?.value;
    const numChapters = parseInt(document.getElementById('numChapters')?.value);
    const passagesPerChapter = parseInt(document.getElementById('passagesPerChapter')?.value);
    const wordsPerPassage = parseInt(document.getElementById('wordsPerPassage')?.value);

    if (!genre || !characters || !numChapters || !passagesPerChapter || !wordsPerPassage) {
        showToast('Please fill in all fields', 'error');
        return;
    }

    const totalWordCount = numChapters * passagesPerChapter * wordsPerPassage;

    // Add a message to chat asking for story generation
    const userMessage = `Generate a new ${genre} story with these characters: ${characters}. Structure: ${numChapters} chapters, ${passagesPerChapter} passages per chapter, ${wordsPerPassage} words per passage (Total: ${totalWordCount} words).`;
    
    chatInput.value = userMessage;
    handleChatSend();
}

// Expose download function
window.downloadStory = downloadStory;
