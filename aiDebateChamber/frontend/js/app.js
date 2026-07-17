// ============================================================
// PRODUCTION LOGIC (CONNECTS TO BACKEND)
// ============================================================

let currentTopic = "";
let lastSpeaker = null;
let lastMessage = "";
let currentRound = 1;

// ============ AUTO DEBATE ============
let autoMode = false;
let autoInterval = null;

function toggleAutoDebate() {
    if (autoMode) {
        stopAutoDebate();
    } else {
        startAutoDebate();
    }
}

function startAutoDebate() {
    autoMode = true;
    const btn = document.getElementById('autoBtn');
    const stopBtn = document.getElementById('stopBtn');
    if (btn) {
        btn.textContent = '▶ Running...';
        btn.style.background = '#22c55e';
        btn.disabled = true;
    }
    if (stopBtn) {
        stopBtn.style.display = 'inline-block';
    }
    statusText.textContent = '🤖 Auto Debate Running...';
    
    autoInterval = setInterval(() => {
        if (autoMode) {
            const nextBtn = document.getElementById('nextTurnBtn');
            if (nextBtn && !nextBtn.disabled) {
                nextBtn.click();
            }
        }
    }, 15000); // 15 seconds per turn
}

function stopAutoDebate() {
    autoMode = false;
    if (autoInterval) {
        clearInterval(autoInterval);
        autoInterval = null;
    }
    const btn = document.getElementById('autoBtn');
    const stopBtn = document.getElementById('stopBtn');
    if (btn) {
        btn.textContent = '▶ Auto Debate';
        btn.style.background = '#8b5cf6';
        btn.disabled = false;
    }
    if (stopBtn) {
        stopBtn.style.display = 'none';
    }
    statusText.textContent = '⏸ Auto Debate Stopped';
}

// ============ STOP DEBATE ============
function stopDebate() {
    if (autoMode) {
        stopAutoDebate();
    }
    document.getElementById('nextTurnBtn').disabled = true;
    statusText.textContent = '⏹ Debate Stopped by User';
    document.getElementById('stopBtn').style.display = 'none';
    showScores();
}

// ============ SHOW SCORES ============
async function showScores() {
    try {
        statusText.textContent = '📊 Calculating Scores...';
        
        const response = await fetch('http://127.0.0.1:5000/api/machine-learning/evaluate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({})
        });
        
        const data = await response.json();
        
        document.getElementById('judgeOverlay').style.display = 'flex';
        document.getElementById('scoreA').textContent = data.advocate_score + ' / 10';
        document.getElementById('scoreB').textContent = data.challenger_score + ' / 10';
        document.getElementById('barA').style.width = (data.advocate_score * 10) + '%';
        document.getElementById('barB').style.width = (data.challenger_score * 10) + '%';
        document.getElementById('verdictBox').innerHTML = `
            <strong>🏆 ${data.winner}</strong>
            <br><br>
            Advocate: ${data.advocate_score}/10 | Challenger: ${data.challenger_score}/10
        `;
        
        statusText.textContent = '📊 Scores Displayed!';
        
    } catch (err) {
        console.error('Error fetching scores:', err);
        alert('No debate data found. Start a debate first!');
        statusText.textContent = '❌ Error fetching scores';
    }
}

// ============================================================
// UI Elements
// ============================================================
const topicInput = document.getElementById('topicInput');
const startBtn = document.getElementById('startBtn');
const nextBtn = document.getElementById('nextTurnBtn');
const feedA = document.getElementById('feedA');
const feedB = document.getElementById('feedB');
const displayTopic = document.getElementById('displayTopic');
const networkStatus = document.getElementById('networkStatus');
const statusText = document.getElementById('statusText');
const dotA = document.getElementById('dotA');
const dotB = document.getElementById('dotB');
const globalDot = document.getElementById('globalDot');

const API_URL = "http://127.0.0.1:5000/api/debate";

// ============================================================
// Helper Functions
// ============================================================
function toggleTyping(agent, show) {
    const feed = agent === 'A' ? feedA : feedB;
    const existing = document.getElementById('typingIndicator');
    
    if (show) {
        if (!existing) {
            const typingHTML = `<div class="typing-wrapper" id="typingIndicator"><div class="typing-indicator"><div class="typing-dot"></div><div class="typing-dot"></div><div class="typing-dot"></div></div></div>`;
            feed.insertAdjacentHTML('beforeend', typingHTML);
            feed.scrollTop = feed.scrollHeight;
        }
    } else {
        if (existing) existing.remove();
    }
}

function setActive(agent) {
    if (agent === 'A') {
        dotA.classList.add('active');
        dotB.classList.remove('active');
        statusText.textContent = `Awaiting API Response for Agent A... (Round ${currentRound})`;
    } else {
        dotB.classList.add('active');
        dotA.classList.remove('active');
        statusText.textContent = `Awaiting API Response for Agent B... (Round ${currentRound})`;
    }
}

function appendMessage(agent, text, round) {
    toggleTyping(agent, false);
    
    const div = document.createElement('div');
    div.classList.add('msg', agent === 'A' ? 'msg-adv' : 'msg-chal');
    div.innerHTML = `
        <div class="round-tag">Round ${round} · ${agent === 'A' ? 'Advocate' : 'Challenger'}</div>
        <div class="msg-text">${text}</div>
    `;

    const feed = agent === 'A' ? feedA : feedB;
    feed.appendChild(div);
    feed.scrollTop = feed.scrollHeight;
}

function setProcessingState(isLoading) {
    startBtn.disabled = isLoading;
    nextBtn.disabled = isLoading;
    if (isLoading) {
        topicInput.disabled = true;
        networkStatus.textContent = "COMPUTING";
        networkStatus.style.color = "#eab308";
        networkStatus.style.borderColor = "rgba(234,179,8,0.3)";
    } else {
        networkStatus.textContent = "IDLE";
        networkStatus.style.color = "#8b5cf6";
        networkStatus.style.borderColor = "rgba(139,92,246,0.3)";
    }
}

// ============================================================
// Start Debate
// ============================================================
startBtn.addEventListener('click', async () => {
    const topic = topicInput.value.trim();
    if (!topic) return alert("Please enter a custom topic first.");
    
    currentTopic = topic;
    displayTopic.textContent = `"${topic}"`;
    feedA.innerHTML = '';
    feedB.innerHTML = '';
    currentRound = 1;
    
    setProcessingState(true);
    globalDot.classList.add('live');
    
    setActive('A');
    toggleTyping('A', true);

    try {
        const response = await fetch(`${API_URL}/start`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ topic: currentTopic })
        });
        
        const data = await response.json();
        
        lastSpeaker = "A"; 
        lastMessage = data.message || "I defend the topic! (Python Backend generated this)";
        
        appendMessage(lastSpeaker, lastMessage, currentRound);
        
        setProcessingState(false);
        dotA.classList.remove('active');
        statusText.textContent = "API Idle. Click 'Auto Debate' or 'Pass Turn' to continue.";
        
        nextBtn.disabled = false;
        document.getElementById('stopBtn').style.display = 'none';
        
    } catch (err) {
        console.error("Backend connection failed.", err);
        alert("Failed to connect to the AI Backend Python Server on port 5000!");
        setProcessingState(false);
        globalDot.classList.remove('live');
        toggleTyping('A', false);
    }
});

// ============================================================
// Next Turn
// ============================================================
nextBtn.addEventListener('click', async () => {
    setProcessingState(true);
    
    const nextAgent = lastSpeaker === 'A' ? 'B' : 'A';
    setActive(nextAgent);
    toggleTyping(nextAgent, true);

    try {
        const response = await fetch(`${API_URL}/next-turn`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ 
                topic: currentTopic,
                last_speaker: lastSpeaker,
                last_message: lastMessage
            })
        });
        
        const data = await response.json();
        
        //  CHECK FOR DEBATE COMPLETE
        if (data.complete) {
            stopAutoDebate();
            document.getElementById('judgeOverlay').style.display = 'flex';
            document.getElementById('scoreA').textContent = data.advocate_score + ' / 10';
            document.getElementById('scoreB').textContent = data.challenger_score + ' / 10';
            document.getElementById('barA').style.width = (data.advocate_score * 10) + '%';
            document.getElementById('barB').style.width = (data.challenger_score * 10) + '%';
            document.getElementById('verdictBox').innerHTML = `
                <strong> WINNER: ${data.winner}</strong>
                <br><br>
                Advocate: ${data.advocate_score}/10 | Challenger: ${data.challenger_score}/10
            `;
            statusText.textContent = ' Debate Complete! ML Judge has spoken!';
            setProcessingState(false);
            nextBtn.disabled = true;
            document.getElementById('stopBtn').style.display = 'none';
            return;
        }
        
        // Normal turn
        lastSpeaker = data.agent || nextAgent;
        lastMessage = data.message || "I attack the topic! (Python Backend generated this)";
        
        appendMessage(lastSpeaker, lastMessage, currentRound);
        
        if (lastSpeaker === 'B') currentRound++;
        
        setProcessingState(false);
        dotA.classList.remove('active');
        dotB.classList.remove('active');
        statusText.textContent = `Round ${currentRound} - Click 'Pass Turn' for next argument.`;
        nextBtn.disabled = false;
        
        if (autoMode) {
            document.getElementById('stopBtn').style.display = 'inline-block';
        }
        
    } catch (err) {
        console.error(err);
        alert("Agent failed to respond.");
        setProcessingState(false);
        toggleTyping(nextAgent, false);
    }
});

console.log(" AI Debate Chamber Ready!");
console.log(" Click 'Auto Debate' for automatic turns!");
console.log(" Click 'Stop' to stop debate and see scores!");
console.log(" Click 'Scores' to see current scores anytime!");