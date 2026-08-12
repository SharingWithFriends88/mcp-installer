// sidebar/danman-float-init.js — logic for the floating on-page chat bubble.
// Lives in its own file because the extension-page CSP blocks inline scripts
// (the previous inline <script> in danman-float.html never executed).
const messagesDiv = document.getElementById('messages');
const chatInput = document.getElementById('chat-input');
const sendBtn = document.getElementById('send-btn');
const analyzeBtn = document.getElementById('analyze-btn');
const closeBtn = document.getElementById('close-btn');
const minimizeBtn = document.getElementById('minimize-btn');
let chatHistory = [];

function addMessage(role, content) {
  const div = document.createElement('div');
  div.className = 'msg ' + role;
  div.textContent = content;
  messagesDiv.appendChild(div);
  messagesDiv.scrollTop = messagesDiv.scrollHeight;
  chatHistory.push({ role, content });
  // Persist to storage
  chrome.storage.session.set({ danman_float_history: chatHistory }).catch(() => {});
}

function showTyping() {
  const div = document.createElement('div');
  div.className = 'typing';
  div.id = 'typing-indicator';
  div.textContent = 'DANMAN is thinking...';
  messagesDiv.appendChild(div);
  messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function hideTyping() {
  const el = document.getElementById('typing-indicator');
  if (el) el.remove();
}

async function sendMessage() {
  const text = chatInput.value.trim();
  if (!text) return;
  chatInput.value = '';
  sendBtn.disabled = true;

  addMessage('user', text);
  showTyping();

  try {
    const resp = await chrome.runtime.sendMessage({
      type: 'DANMAN_CHAT',
      payload: { message: text, history: chatHistory.slice(-20) }
    });
    hideTyping();
    if (resp && resp.response) {
      addMessage('assistant', resp.response);
    } else if (resp && resp.error) {
      addMessage('system', 'Error: ' + resp.error);
    }
  } catch (e) {
    hideTyping();
    addMessage('system', 'Connection error: ' + e.message);
  }
  sendBtn.disabled = false;
  chatInput.focus();
}

sendBtn.addEventListener('click', sendMessage);
chatInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); }
});

// Auto-resize textarea
chatInput.addEventListener('input', () => {
  chatInput.style.height = 'auto';
  chatInput.style.height = Math.min(chatInput.scrollHeight, 100) + 'px';
});

// Close / minimize buttons communicate with parent content script
closeBtn.addEventListener('click', () => {
  window.parent.postMessage({ type: 'DANMAN_FLOAT_CLOSE' }, '*');
});

minimizeBtn.addEventListener('click', () => {
  window.parent.postMessage({ type: 'DANMAN_FLOAT_MINIMIZE' }, '*');
});

// Analyze page button
analyzeBtn.addEventListener('click', async () => {
  addMessage('system', 'Analyzing current page...');
  try {
    window.parent.postMessage({ type: 'DANMAN_FLOAT_ANALYZE' }, '*');
  } catch (e) {
    addMessage('system', 'Could not analyze page: ' + e.message);
  }
});

// Listen for page analysis results from content script
window.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'DANMAN_PAGE_ANALYSIS') {
    const data = event.data.payload;
    const summary = 'Page: ' + (data.title || 'Unknown') + '\nURL: ' + (data.url || '') +
      '\nHeadings: ' + (data.headings || []).length +
      '\nLinks: ' + (data.links || []).length +
      '\nForms: ' + (data.forms || []).length;
    addMessage('system', summary);
    // Send to DANMAN for analysis
    chrome.runtime.sendMessage({
      type: 'DANMAN_CHAT',
      payload: {
        message: 'Analyze this page data and summarize the key information:\n\n' + JSON.stringify(data, null, 2),
        history: chatHistory.slice(-10)
      }
    }).then(resp => {
      if (resp && resp.response) addMessage('assistant', resp.response);
    }).catch(() => {});
  }
});

// Restore chat history on load
chrome.storage.session.get('danman_float_history').then(data => {
  if (data.danman_float_history) {
    chatHistory = data.danman_float_history;
    chatHistory.forEach(msg => {
      const div = document.createElement('div');
      div.className = 'msg ' + msg.role;
      div.textContent = msg.content;
      messagesDiv.appendChild(div);
    });
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
  }
}).catch(() => {});
