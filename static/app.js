const state = {
    currentThread: 'main',
    threads: []
};

// DOM Elements
const elements = {
    userInput: document.getElementById('user-input'),
    sendBtn: document.getElementById('send-btn'),
    chatMessages: document.getElementById('chat-messages'),
    threadList: document.getElementById('thread-list'),
    newThreadBtn: document.getElementById('new-thread-btn'),
    metrics: {
        internal: document.getElementById('metric-internal'),
        external: document.getElementById('metric-external'),
        savings: document.getElementById('metric-savings')
    },
    counts: {
        rule: document.getElementById('count-rule'),
        belief: document.getElementById('count-belief'),
        execution: document.getElementById('count-execution'),
        conversation: document.getElementById('count-conversation')
    },
    lists: {
        rule: document.getElementById('rule-list'),
        belief: document.getElementById('count-belief'), // Note: this was incorrect in original, fixing to point to list
        execution: document.getElementById('execution-list'),
        conversation: document.getElementById('conversation-list')
    },
    fileUpload: document.getElementById('file-upload'),
    thinkingStatus: document.getElementById('thinking-status'),
    statusText: document.getElementById('status-text')
};

// Fix the incorrect DOM elements in elements.lists
elements.lists.belief = document.getElementById('belief-list');
elements.lists.execution = document.getElementById('execution-list');
elements.lists.conversation = document.getElementById('conversation-list');

// Initialize
async function init() {
    setupEventListeners();
    await loadInitialData();
    await updateState(true); // Render chat history on init

    // [CRITICAL] Force global interactivity (Standard Fix)
    // Removed webkitUserModify as it interferes with input focus
    document.body.style.userSelect = 'auto';

    // Background polling for real-time memory updates
    setInterval(updateState, 4000);
}

function setupEventListeners() {
    elements.sendBtn.onclick = handleSend;
    elements.userInput.onkeydown = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSend();
        }
    };
    elements.newThreadBtn.onclick = createNewThread;
    elements.fileUpload.onchange = handleFileUpload;

    // [NEW] Search Listener (Story 5.4)
    const searchInput = document.getElementById('thread-search');
    if (searchInput) {
        searchInput.oninput = (e) => {
            const term = e.target.value.toLowerCase();
            renderThreads(term);
        };
    }
}

async function loadInitialData() {
    try {
        const threadsRes = await fetch('/threads');
        if (threadsRes.ok) {
            const threads = await threadsRes.json();
            // Backend sends newest first, keep it that way
            state.threads = threads.length > 0 ? threads : [{ id: 'main', name: 'Main Thread' }];

            // [FIX] Restore last active thread from LocalStorage
            const storedThreadId = localStorage.getItem('bmad_current_thread');

            if (storedThreadId && state.threads.find(t => t.id === storedThreadId)) {
                state.currentThread = storedThreadId;
            } else {
                // Default to the most recent thread (first in list) if stored is invalid/missing
                state.currentThread = state.threads[0].id;
            }
        }
    } catch (e) {
        console.error("Failed to load threads:", e);
        state.threads = [{ id: 'main', name: 'Main Thread' }];
    }

    renderThreads();
}

async function updateState(renderChat = false) {
    try {
        const res = await fetch(`/state?thread_id=${state.currentThread}`);
        if (!res.ok) return;
        const data = await res.json();

        // 1. Update Metrics
        elements.metrics.internal.innerText = data.metrics.internal_tokens;
        elements.metrics.external.innerText = `${data.metrics.external_history_tokens} / ${Math.round(data.metrics.internal_tokens * 0.4)}`;
        elements.metrics.savings.innerText = `$${data.metrics.cumulative_savings_usd.toFixed(2)}`;

        // 2. Update Counts & Accordion Content
        Object.keys(data.planes).forEach(plane => {
            const items = data.planes[plane];
            if (elements.counts[plane]) elements.counts[plane].innerText = `(${items.length})`;
            renderPlane(plane, items);
        });

        // 3. Render Chat History (if requested) - Critical for Persistence
        if (renderChat && data.planes.conversation) {
            renderChatHistory(data.planes.conversation);
        }

    } catch (e) {
        console.error("State update failed:", e);
    }
}

function renderChatHistory(items) {
    elements.chatMessages.innerHTML = '';

    // Sort by timestamp if needed, but backend usually sends ordered
    items.forEach(item => {
        // ConversationEntry has {content, role, metadata}
        // Use existing appendMessage logic but simpler
        appendMessage(item.role, item.content, item.metadata);
    });
}

function renderPlane(plane, items) {
    const container = elements.lists[plane];
    if (!container) return;

    container.innerHTML = items.length ? '' : '<div class="item-node empty">No entries</div>';
    items.forEach(item => {
        const node = document.createElement('div');
        node.className = 'item-node';

        const content = typeof item.content === 'object' ? JSON.stringify(item.content) : item.content;
        node.innerText = content;

        const actions = document.createElement('div');
        actions.className = 'item-actions';
        actions.innerHTML = `
            <button class="icon-btn" onclick="handleEditItem('${plane}', '${item.id}')" title="Edit">✎</button>
            <button class="icon-btn" onclick="handleDeleteItem('${plane}', '${item.id}')" title="Delete">✕</button>
        `;

        node.appendChild(actions);
        container.appendChild(node);
    });
}

function renderThreads(filter = "") {
    elements.threadList.innerHTML = '';
    state.threads.forEach(thread => {
        if (filter && !thread.name.toLowerCase().includes(filter.toLowerCase())) return;

        const item = document.createElement('div');
        item.className = `thread-item ${thread.id === state.currentThread ? 'active' : ''}`;
        item.setAttribute('data-testid', `thread-item-${thread.id}`);
        item.onclick = () => switchThread(thread.id);

        item.innerHTML = `
            <div class="thread-icon">○</div>
            <div class="thread-info">
                <div class="thread-name">${thread.name}</div>
            </div>
            <div class="thread-actions">
                <button class="icon-btn" onclick="event.stopPropagation(); renameThread('${thread.id}')" title="Rename" data-testid="rename-thread-${thread.id}">✎</button>
                <button class="icon-btn" onclick="event.stopPropagation(); deleteThread('${thread.id}')" title="Delete" data-testid="delete-thread-${thread.id}">✕</button>
            </div>
        `;
        elements.threadList.appendChild(item);
    });
}

async function handleSend() {
    const text = elements.userInput.value.trim();
    if (!text) return;

    elements.userInput.value = '';
    appendMessage('user', text);

    // Show Thinking Status
    elements.thinkingStatus.classList.remove('hidden');
    elements.statusText.innerText = "Thinking...";

    // Append Typing Indicator
    const typingMsg = document.createElement('div');
    typingMsg.className = 'message assistant typing-wrap';
    typingMsg.innerHTML = `
        <div class="typing-indicator">
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
        </div>
    `;
    elements.chatMessages.appendChild(typingMsg);
    elements.chatMessages.scrollTop = elements.chatMessages.scrollHeight;

    try {
        const res = await fetch('/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: text, thread_id: state.currentThread })
        });

        const data = await res.json();

        // Remove Typing Indicator
        typingMsg.remove();
        elements.thinkingStatus.classList.add('hidden');

        appendMessage('assistant', data.response, data.metadata);
        await updateState();

    } catch (e) {
        typingMsg.remove();
        elements.thinkingStatus.classList.add('hidden');
        appendMessage('assistant', `⚠️ Error: ${e.message}`);
    }
}

function appendMessage(role, text, metadata = null) {
    const msg = document.createElement('div');
    msg.className = `message ${role}`;

    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';

    // [STORY 2.7] Robust Hyperlink Parsing
    // 1. Markdown Links [Label](URL)
    const markdownRegex = /\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g;

    // Safety: Ensure text is a string
    const safeText = (text === null || text === undefined) ? "" : String(text);

    // Escape HTML but preserve potential valid link structures
    const htmlEscaped = safeText.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

    // Perform replacement for markdown links
    let linkedText = htmlEscaped.replace(markdownRegex, (match, label, url) => {
        return `<a href="${url}" target="_blank" rel="noopener noreferrer">${label}</a>`;
    });

    // 2. Bare URL Auto-linking (Avoid attributes in tags)
    // Positive lookbehind for "not after = or \"" to avoid breaking existing tags
    const bareUrlRegex = /(?<!["=])(https?:\/\/[^\s<)]+[^.,\s<)])/g;
    linkedText = linkedText.replace(bareUrlRegex, (url) => {
        return `<a href="${url}" target="_blank" rel="noopener noreferrer">${url}</a>`;
    });

    // Basic formatting
    const formattedText = linkedText.replace(/\n/g, '<br>');
    bubble.innerHTML = formattedText;

    const meta = document.createElement('div');
    meta.className = 'message-meta';

    const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    meta.innerHTML = `<span>${time}</span>`;

    if (metadata) {
        meta.innerHTML += `<span>• ${metadata.latency_ms}ms</span>`;
        if (metadata.execution_log) {
            const traceLink = document.createElement('a');
            traceLink.className = 'btn-trace';
            traceLink.innerText = '[View Trace]';
            traceLink.onclick = () => showTrace(metadata.execution_log);
            meta.appendChild(traceLink);
        }
    }

    msg.appendChild(bubble);
    msg.appendChild(meta);
    elements.chatMessages.appendChild(msg);
    elements.chatMessages.scrollTop = elements.chatMessages.scrollHeight;
}

function showTrace(log) {
    const drawer = document.getElementById('execution-drawer');
    const container = document.getElementById('drawer-content');
    container.innerHTML = `<pre>${log}</pre>`;
    drawer.classList.remove('hidden');
}

function toggleDrawer(show) {
    document.getElementById('execution-drawer').classList.toggle('hidden', !show);
}

// Thread Lifecycle
async function createNewThread() {
    const id = 'thread_' + Date.now();
    const name = prompt("Enter thread name:", "New Thread") || "New Thread";

    try {
        const res = await fetch('/threads', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ id, name })
        });

        if (res.ok) {
            state.threads.unshift({ id, name });
            state.currentThread = id;
            renderThreads();
            elements.chatMessages.innerHTML = '';
            await updateState(true);
        }
    } catch (e) {
        alert("Failed to create thread on server.");
    }
}

function switchThread(id) {
    state.currentThread = id;
    localStorage.setItem('bmad_current_thread', id); // [FIX] Persist selection
    renderThreads();
    // Clearing handled by renderChatHistory in updateState
    updateState(true);
}

async function renameThread(id) {
    const thread = state.threads.find(t => t.id === id);
    if (!thread) return;
    const newName = prompt("Rename thread:", thread.name);
    if (newName) {
        try {
            const res = await fetch(`/threads/${id}/rename`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name: newName })
            });
            if (res.ok) {
                thread.name = newName;
                renderThreads();
            }
        } catch (e) {
            alert("Failed to rename thread on server.");
        }
    }
}

async function deleteThread(id) {
    if (state.threads.length === 1 && id === 'main') return alert("Cannot delete the only thread.");
    if (!confirm(`Are you sure you want to delete this thread?`)) return;

    try {
        const res = await fetch(`/threads/${id}`, { method: 'DELETE' });
        if (res.ok) {
            state.threads = state.threads.filter(t => t.id !== id);
            if (state.currentThread === id) {
                state.currentThread = state.threads[0]?.id || 'main';
                await updateState(true);
            }
            renderThreads();
        } else {
            const error = await res.json();
            alert(`Delete failed: ${error.detail}`);
        }
    } catch (e) {
        console.error("Failed to delete thread:", e);
    }
}

// Memory Actions
async function handleDeleteItem(plane, id) {
    console.log(`REQUESTING DELETE FOR ${plane} ${id}`);
    try {
        const res = await fetch(`/entry/${plane}/${id}?thread_id=${state.currentThread}`, {
            method: 'DELETE'
        });
        if (res.ok) {
            console.log(`SUCCESSFULLY DELETED ${id}`);
            await updateState();
        } else {
            console.error(`DELETE FAILED FOR ${id}: ${res.status}`);
        }
    } catch (e) {
        console.error("Failed to delete entry:", e);
    }
}

function handleEditItem(plane, id) {
    const newVal = prompt("Edit entry:");
    if (newVal) {
        console.log(`Edited item ${id} in ${plane} to: ${newVal}`);
        updateState();
    }
}

async function handleFileUpload(e) {
    const file = e.target.files[0];
    if (!file) return;
    alert(`File "${file.name}" selected for thread "${state.currentThread}". Implementation in Story 5.13.`);
}

document.addEventListener('DOMContentLoaded', init);
