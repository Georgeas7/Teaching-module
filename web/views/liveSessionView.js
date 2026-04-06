// ===================================
// LIVE SESSION VIEW (Teaching Mode)
// ===================================

/**
 * This view adapts the existing Senku teaching mode to be session-aware.
 * Handles PREPARING → LIVE state transitions with auto-start teaching.
 */

let sessionPollingInterval = null;
let sessionMonitoringInterval = null;  // NEW: Monitor appState changes
let teachingStarted = false; // CRITICAL: Guard against multiple starts

// CRITICAL FIX #1: Get live reference (always reads fresh from appState)
function getSessionRef(sessionId) {
  return appState.sessions.find(s => s.id === sessionId);
}

function renderLiveSessionView(container, params) {
  const sessionId = params.id;
  const session = getSessionRef(sessionId);  // FIX: Use getter for fresh reference

  if (!session) {
    container.innerHTML = `
      <div class="empty-state">
        <h3>Session Not Found</h3>
        <p>The session you're looking for doesn't exist.</p>
        <button class="btn-secondary" onclick="history.back()">Go Back</button>
      </div>
    `;
    return;
  }

  // Verify user has access to this session
  if (appState.role === 'teacher' && session.teacherId !== appState.user.id) {
    container.innerHTML = `
      <div class="empty-state">
        <h3>Access Denied</h3>
        <p>You don't have access to this session.</p>
        <button class="btn-secondary" onclick="history.back()">Go Back</button>
      </div>
    `;
    return;
  }

  if (appState.role === 'class' && session.classId !== appState.user.classId) {
    container.innerHTML = `
      <div class="empty-state">
        <h3>Access Denied</h3>
        <p>This session is not for your class.</p>
        <button class="btn-secondary" onclick="history.back()">Go Back</button>
      </div>
    `;
    return;
  }

  // Determine status badge
  const statusBadge = session.status === 'live'
    ? '<span class="badge badge-live">🔴 LIVE</span>'
    : session.status === 'preparing'
    ? '<span class="badge badge-upcoming">⏳ PREPARING</span>'
    : '<span class="badge">' + session.status + '</span>';

  // Mark session as active
  setTeachingActive(session);

  // Build clean, minimal live session layout
  container.innerHTML = `
    <div class="live-session-container">
      <!-- Minimal Header - just status and exit -->
      <div class="session-live-header minimal-header">
        <div class="session-controls">
          <span id="statusBadge">${statusBadge}</span>
          <button class="btn-icon" id="exitSessionBtn" title="Exit Session">
            <svg width="20" height="20" viewBox="0 0 20 20" fill="currentColor">
              <path d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z"/>
            </svg>
          </button>
        </div>
      </div>

      <!-- Projector Layout: Avatar (left) + Content (right) -->
      <div class="projector-layout" id="projectorLayout">
        <!-- LEFT PANEL: Avatar -->
        <div class="projector-left">
          <div class="projector-avatar-wrap" id="avatarProjectorHome">
            <!-- Avatar canvas will be moved here -->
          </div>
          <div class="projector-controls minimal-controls">
            <button class="btn-control" id="pauseBtn" style="display: none;" title="Pause">
              <svg width="24" height="24" viewBox="0 0 20 20" fill="currentColor">
                <path d="M6 4h3v12H6V4zM11 4h3v12h-3V4z" />
              </svg>
            </button>
            <button class="btn-control btn-stop" id="stopBtn" title="Stop Teaching">
              <svg width="24" height="24" viewBox="0 0 20 20" fill="currentColor">
                <rect x="5" y="5" width="10" height="10" />
              </svg>
            </button>
          </div>
        </div>

        <!-- RIGHT PANEL: Lecture Text -->
        <div class="projector-right">
          <div class="projector-progress minimal-progress">
            <div class="progress-bar-large">
              <div class="progress-fill-large" id="teachingProgress"></div>
            </div>
            <span class="progress-counter" id="lessonCounter"></span>
          </div>
          <div class="projector-text-panel" id="lectureDisplay">
            <div class="lecture-content" id="lectureContent">
              <p class="waiting-text">
                ${session.pdfHash ? 'Waiting for session to start...' : 'No PDF uploaded for this session'}
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  `;

  // Setup event listeners
  const exitBtn = container.querySelector('#exitSessionBtn');
  const stopBtn = container.querySelector('#stopBtn');
  const pauseBtn = container.querySelector('#pauseBtn');

  exitBtn.addEventListener('click', () => {
    stopSessionMonitoring();  // FIX: Use monitoring
    teachingStarted = false; // Reset guard
    if (confirm('Exit this session?')) {
      resetTeachingState();
      const freshSession = getSessionRef(sessionId);
      if (appState.role === 'teacher') {
        Router.navigate('#teacher-class/' + freshSession.classId);
      } else {
        Router.navigate('#class');
      }
    }
  });

  stopBtn.addEventListener('click', () => {
    stopSessionMonitoring();  // FIX: Use monitoring
    teachingStarted = false; // Reset guard
    stopLiveSession(container, sessionId);
  });

  pauseBtn.addEventListener('click', () => {
    pauseLiveSession();
  });

  // Handle based on session status
  if (session.pdfHash) {
    if (session.status === 'live') {
      // Session is LIVE - start teaching immediately
      console.log('[LiveSession] Session is LIVE - checking if teaching already started...');

      // CRITICAL: Guard against multiple starts
      if (!teachingStarted && !appState.teachingActive) {
        console.log('[LiveSession] Starting teaching for first time');
        teachingStarted = true; // Lock immediately BEFORE async call
        setTimeout(() => {
          const freshSession = getSessionRef(sessionId);
          startLiveSessionTeaching(container, freshSession);
        }, 100);
      } else {
        console.log('[LiveSession] Teaching already started, skipping duplicate call');
      }
    } else if (session.status === 'preparing') {
      // Session is PREPARING - wait for LIVE then start
      console.log('[LiveSession] Session is PREPARING - waiting for LIVE');
      showPreparingState(container, session);
      startSessionMonitoring(container, sessionId);  // FIX: Use monitoring instead of polling
    } else {
      console.log('[LiveSession] Session status:', session.status, '- waiting...');
      showPreparingState(container, session);
      startSessionMonitoring(container, sessionId);  // FIX: Use monitoring instead of polling
    }
  } else {
    console.log('[LiveSession] No PDF hash - teaching cannot start');
    document.getElementById('lectureContent').innerHTML = `
      <div style="text-align: center; padding: 2rem; color: var(--text-secondary);">
        <p>⚠️ No teaching material uploaded for this session</p>
      </div>
    `;
  }
}

/**
 * Show preparing state UI - minimal, clean
 */
function showPreparingState(container, session) {
  const lectureContent = document.getElementById('lectureContent');
  if (lectureContent) {
    lectureContent.innerHTML = `
      <div class="preparing-state">
        <div class="spinner"></div>
        <p class="preparing-text">Class will begin automatically...</p>
      </div>
    `;
  }
}

/**
 * Monitor session status via appState changes (FIXED)
 * Reacts to scheduler syncs, doesn't poll backend directly
 */
function startSessionMonitoring(container, sessionId) {
  stopSessionMonitoring();  // Clear any existing

  console.log('[Monitor] Starting appState monitor for:', sessionId);

  sessionMonitoringInterval = setInterval(() => {
    // Get fresh session from appState (scheduler keeps this updated)
    const session = getSessionRef(sessionId);
    if (!session) {
      console.log('[Monitor] Session no longer exists');
      stopSessionMonitoring();
      return;
    }

    // Stop monitoring if teaching already active
    if (teachingStarted || appState.teachingActive) {
      console.log('[Monitor] Teaching active, stopping monitor');
      stopSessionMonitoring();
      return;
    }

    // Update status badge
    const statusBadge = document.getElementById('statusBadge');
    if (statusBadge) {
      if (session.status === 'live') {
        statusBadge.innerHTML = '<span class="badge badge-live">🔴 LIVE</span>';
      } else if (session.status === 'preparing') {
        statusBadge.innerHTML = '<span class="badge badge-upcoming">⏳ PREPARING</span>';
      }
    }

    // If session becomes LIVE, start teaching ONCE
    if (session.status === 'live' && !teachingStarted && !appState.teachingActive) {
      console.log('[Monitor] Session is now LIVE - starting teaching!');
      teachingStarted = true;  // Lock IMMEDIATELY
      stopSessionMonitoring();  // Stop monitoring

      // Start teaching with fresh session reference
      startLiveSessionTeaching(container, session);
    }
  }, 1000);  // Check every 1 second (appState updated every 3s by scheduler)
}

/**
 * Stop session monitoring
 */
function stopSessionMonitoring() {
  if (sessionMonitoringInterval) {
    clearInterval(sessionMonitoringInterval);
    sessionMonitoringInterval = null;
  }
}

async function startLiveSessionTeaching(container, session) {
  if (!session.pdfHash) {
    console.error('[LiveSession] No PDF hash for session');
    return;
  }

  console.log('[LiveSession] Initializing teaching for session:', session.id);

  // Get fresh session reference (in case it's updated during initialization)
  let freshSession = getSessionRef(session.id) || session;

  // Wait for avatar to be ready (with timeout)
  let avatarReady = false;
  let attempts = 0;
  const maxAttempts = 20; // 10 seconds max wait

  while (!avatarReady && attempts < maxAttempts) {
    if (window.SenkuAvatar && window.SenkuAvatar.isReady && window.SenkuAvatar.isReady()) {
      avatarReady = true;
      console.log('[LiveSession] ✅ Avatar is ready');
      break;
    }
    attempts++;
    console.log(`[LiveSession] Waiting for avatar... (${attempts}/${maxAttempts})`);
    await new Promise(resolve => setTimeout(resolve, 500));
  }

  if (!avatarReady) {
    console.warn('[LiveSession] Avatar not ready after timeout - continuing anyway');
  }

  // Unlock audio on first user interaction
  if (window.SenkuAvatar && window.SenkuAvatar.unlockAudio) {
    window.SenkuAvatar.unlockAudio();
  }

  // Enter projector mode
  console.log('[LiveSession] Entering projector mode');
  document.documentElement.classList.add('projector-active');

  // Move avatar container to projector
  const avatarEl = document.getElementById('avatarContainer');
  const projectorHome = document.getElementById('avatarProjectorHome');
  if (avatarEl && projectorHome) {
    console.log('[LiveSession] Moving avatar to projector home');
    projectorHome.appendChild(avatarEl);
  } else {
    console.error('[LiveSession] Avatar container or projector home not found!', {
      avatarEl: !!avatarEl,
      projectorHome: !!projectorHome
    });
  }

  // Show minimal waiting state
  document.getElementById('lectureContent').innerHTML = `
    <div class="preparing-state">
      <div class="spinner"></div>
      <p class="preparing-text">Loading lesson...</p>
    </div>
  `;

  appState.teachingActive = true;

  try {
    console.log('[LiveSession] 🚀 Starting teaching with PDF hash:', freshSession.pdfHash);

    // Connect to unified server on port 5000
    const API_BASE = '/api';
    console.log('[LiveSession] Calling API:', `${API_BASE}/teach`);

    const response = await fetch(`${API_BASE}/teach`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        pdf_hash: freshSession.pdfHash,
        session_id: freshSession.id,
        voice_enabled: appState.voiceEnabled
      })
    });

    if (!response.ok) {
      throw new Error(`Teaching API failed: ${response.status} ${response.statusText}`);
    }

    console.log('[LiveSession] ✅ Teaching API connected, starting SSE stream...');

    // Process SSE stream (reuse logic from original app.js)
    const reader = response.body.getReader();
    appState.teachingReader = reader;
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value, { stream: true });
      buffer += chunk;

      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.substring(6).trim());
            if (data) {
              console.log('[LiveSession] 📨 SSE event:', data.type);
              handleLiveTeachingUpdate(data, container);
            }
          } catch (e) {
            console.error('[LiveSession] SSE parse error:', e, 'Line:', line);
          }
        }
      }
    }

    console.log('Teaching session completed');
    console.log('[LiveSession] ✅ Teaching completed successfully');

    // Reset guards
    teachingStarted = false;
    appState.teachingActive = false;

    // Mark session as completed (async call to backend)
    updateSessionStatus(session.id, 'completed').catch(error => {
      console.error('[LiveSession] Failed to mark session as completed:', error);
    });

  } catch (error) {
    console.error('[LiveSession] ❌ Teaching error:', error);

    // Reset guards on error
    teachingStarted = false;
    appState.teachingActive = false;

    if (error.name !== 'AbortError') {
      console.error('[LiveSession] Error details:', error.message);
    }
    stopLiveSession(container, session.id);
  }
}

function handleLiveTeachingUpdate(data, container) {
  // Removed duplicate console.log - already logged in SSE loop
  if (data.type === 'lesson_start') {
    console.log('[LiveSession] 📚 Lesson started');
  }

  if (data.type === 'stopped') {
    stopLiveSession(container, appState.currentSession.id);
    return;
  }

  if (data.error) {
    console.error('[LiveSession] Teaching error:', data.error);
    return;
  }

  const { type, unit_number, lecture_display, lecture, sentence_index, sentence_text, audio_url, sentences, progress } = data;

  // Update progress
  if (progress) {
    const [current, total] = progress.split('/').map(Number);
    if (current && total) {
      document.getElementById('teachingProgress').style.width = `${(current / total) * 100}%`;
      document.getElementById('lessonCounter').textContent = `${current} / ${total}`;
    }
  }

  if (unit_number !== undefined) {
    document.getElementById('currentLessonTitle').textContent = `Unit ${unit_number}`;
  }

  const lectureContent = document.getElementById('lectureContent');

  if (type === 'lesson_start') {
    const displayText = lecture_display || lecture;
    if (sentences && sentences.length > 0) {
      lectureContent.innerHTML = sentences.map((s, idx) =>
        `<span class="sentence" data-index="${idx}">${s} </span>`
      ).join('');
    } else if (displayText) {
      lectureContent.textContent = displayText;
    }
  } else if (type === 'qa_audio') {
    const textToSpeak = data.text || '';

    if (window.SenkuAvatar && window.SenkuAvatar.isReady() && audio_url) {
      if (!appState.audioController) {
        appState.audioController = new AbortController();
      }
      const signal = appState.audioController.signal;

      const fullUrl = audio_url.startsWith('http') ? audio_url : audio_url;
      fetch(fullUrl, { signal })
        .then(res => res.arrayBuffer())
        .then(buf => window.SenkuAvatar.speakAudioBuffer(buf, textToSpeak))
        .catch(err => {
          if (err.name !== 'AbortError') {
            if (textToSpeak) window.SenkuAvatar.speakSentence(textToSpeak);
          }
        });
    }
  } else if (type === 'sentence_start') {
    if (sentence_index !== undefined) {
      lectureContent.querySelectorAll('.sentence').forEach((el, idx) => {
        if (idx < sentence_index) {
          el.classList.remove('active');
          el.classList.add('spoken');
        } else if (idx === sentence_index) {
          el.classList.add('active');
          el.classList.remove('spoken');
        } else {
          el.classList.remove('active', 'spoken');
        }
      });

      const activeSentence = lectureContent.querySelector('.sentence.active');
      if (activeSentence) {
        activeSentence.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }

      const textToSpeak = sentence_text || (sentences && sentences[sentence_index]) || '';
      if (window.SenkuAvatar && window.SenkuAvatar.isReady()) {
        console.log('[LiveSession] 🗣️ Avatar speaking sentence:', sentence_index);
        if (audio_url) {
          if (!appState.audioController) {
            appState.audioController = new AbortController();
          }
          const signal = appState.audioController.signal;
          const fullUrl = audio_url.startsWith('http') ? audio_url : audio_url;

          fetch(fullUrl, { signal })
            .then(res => res.arrayBuffer())
            .then(buf => window.SenkuAvatar.speakAudioBuffer(buf, textToSpeak))
            .catch(err => {
              if (err.name !== 'AbortError' && textToSpeak) {
                console.log('[LiveSession] Audio fetch failed, using TTS fallback');
                window.SenkuAvatar.speakSentence(textToSpeak);
              }
            });
        } else if (textToSpeak) {
          console.log('[LiveSession] No audio URL, using TTS');
          window.SenkuAvatar.speakSentence(textToSpeak);
        }
      } else {
        console.warn('[LiveSession] ⚠️ Avatar not ready, skipping speech');
      }
    }
  } else if (type === 'sentence_end') {
    if (sentence_index !== undefined) {
      const el = lectureContent.querySelector(`.sentence[data-index="${sentence_index}"]`);
      if (el) {
        el.classList.remove('active');
        el.classList.add('spoken');
      }
      if (window.SenkuAvatar && window.SenkuAvatar.isReady()) {
        window.SenkuAvatar.stopSpeaking();
      }
    }
  } else if (type === 'lesson_end') {
    lectureContent.querySelectorAll('.sentence').forEach(el => {
      el.classList.remove('active');
      el.classList.add('spoken');
    });
    if (window.SenkuAvatar && window.SenkuAvatar.isReady()) {
      window.SenkuAvatar.stopSpeaking();
    }
  }
}

function stopLiveSession(container, sessionId) {
  console.log('[LiveSession] 🛑 Stopping teaching session');

  // FIX: Clear monitoring interval
  stopSessionMonitoring();

  // Reset guards immediately
  teachingStarted = false;
  appState.teachingActive = false;

  document.documentElement.classList.remove('projector-active');

  const avatarEl = document.getElementById('avatarContainer');
  const homeEl = document.getElementById('avatarIdleHome');
  if (avatarEl && homeEl) {
    homeEl.appendChild(avatarEl);
  }

  if (appState.teachingReader) {
    appState.teachingReader.cancel();
    appState.teachingReader = null;
  }

  if (appState.audioController) {
    appState.audioController.abort();
    appState.audioController = null;
  }

  if (window.SenkuAvatar && window.SenkuAvatar.isReady()) {
    window.SenkuAvatar.stopSpeaking();
  }

  // Stop teaching engine
  fetch('/api/teach/stop', { method: 'POST' }).catch(console.error);

  // CRITICAL: Call the END SESSION API to properly mark as completed
  // This sets the 'ended_manually' flag so the session NEVER reappears
  fetch(`/api/sessions/${sessionId}/end`, { method: 'POST' })
    .then(response => response.json())
    .then(data => {
      if (data.success) {
        console.log('[LiveSession] ✅ Session ended via backend API');
        // Update local state to match backend
        const freshSession = getSessionRef(sessionId);
        if (freshSession) {
          freshSession.status = 'completed';
          storageService.saveSessions(appState.sessions);
        }
      } else {
        console.error('[LiveSession] ❌ Backend end API failed:', data.message);
      }
    })
    .catch(error => {
      console.error('[LiveSession] ❌ End session API error:', error);
    });

  resetTeachingState();

  // Navigate back to dashboard (NOT to teaching page)
  // FIX: Use fresh session reference
  const freshSession = getSessionRef(sessionId);
  if (freshSession) {
    if (appState.role === 'teacher') {
      Router.navigate('#teacher-class/' + freshSession.classId);
    } else {
      Router.navigate('#class');
    }
  } else {
    // Session deleted, navigate to default
    if (appState.role === 'teacher') {
      Router.navigate('#teacher');
    } else {
      Router.navigate('#class');
    }
  }
}

function pauseLiveSession() {
  fetch('/api/teach/pause', { method: 'POST' })
    .then(res => res.json())
    .then(data => {
      appState.teachingPaused = data.paused;
      const btn = document.getElementById('pauseBtn');
      if (btn) {
        btn.innerHTML = data.paused ?
          '<svg width="20" height="20" viewBox="0 0 20 20" fill="currentColor"><path d="M6 4l10 6-10 6V4z"/></svg> Resume' :
          '<svg width="20" height="20" viewBox="0 0 20 20" fill="currentColor"><path d="M6 4h3v12H6V4zM11 4h3v12h-3V4z"/></svg> Pause';
      }
    })
    .catch(console.error);
}

// Export
if (typeof module !== 'undefined' && module.exports) {
  module.exports = renderLiveSessionView;
}
