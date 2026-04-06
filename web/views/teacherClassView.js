// ===================================
// TEACHER CLASS WORKSPACE VIEW
// ===================================

function renderTeacherClassView(container, params) {
  const classId = params.id;
  const cls = DataService.getClass(classId);

  if (!cls || !appState.user.assignedClasses.includes(classId)) {
    container.innerHTML = `
      <div class="empty-state">
        <h3>Class Not Found</h3>
        <p>You don't have access to this class.</p>
      </div>
    `;
    return;
  }

  selectedClassId = classId; // Store for session creation

  container.innerHTML = `
    <div class="teacher-workspace">
      <div class="workspace-header">
        <button class="btn-secondary" onclick="Router.navigate('#teacher')">← Back to Classes</button>
        <div>
          <h1>${cls.name}</h1>
          <p>${cls.description || ''}</p>
        </div>
      </div>

      <div class="workspace-content">
        <!-- New Session Form -->
        <div class="session-creator">
          <h2>Create New Session</h2>
          <form id="sessionForm">
            <div class="form-row">
              <div class="form-group">
                <label for="sessionTitle">Session Title *</label>
                <input type="text" id="sessionTitle" name="title" placeholder="e.g., Chapter 5: Photosynthesis" required />
              </div>

              <div class="form-group">
                <label for="sessionDate">Scheduled Date *</label>
                <input type="date" id="sessionDate" name="date" required />
              </div>

              <div class="form-group">
                <label for="sessionTime">Scheduled Time *</label>
                <input type="time" id="sessionTime" name="time" required />
              </div>
            </div>

            <div class="form-row">
              <div class="form-group">
                <label for="sessionDuration">Duration (minutes)</label>
                <input type="number" id="sessionDuration" name="duration" placeholder="45" min="5" max="300" />
              </div>

              <div class="form-group">
                <label for="sessionNotes">Notes</label>
                <textarea id="sessionNotes" name="notes" placeholder="Optional notes about the session..."></textarea>
              </div>
            </div>

            <!-- PDF Upload Section -->
            <div class="form-group">
              <label>Upload Teaching PDF</label>
              <div class="upload-zone" id="uploadZone" style="border: 2px dashed var(--primary-color); padding: 2rem; border-radius: 0.5rem; text-align: center; cursor: pointer;">
                <input type="file" id="fileInput" accept=".pdf" hidden>
                <div style="font-size: 2rem; margin-bottom: 0.5rem;">📄</div>
                <p><strong>Drop PDF here or click to browse</strong></p>
                <p style="font-size: 0.875rem; color: var(--text-secondary);">Max file size: 100MB</p>
                <div id="fileInfo" style="display: none; margin-top: 1rem; text-align: left; background: #f0f0f0; padding: 1rem; border-radius: 0.25rem;">
                  <p>Selected: <strong id="selectedFileName"></strong></p>
                  <button type="button" class="btn-sm" onclick="resetFileUpload()" style="margin-top: 0.5rem;">Change File</button>
                </div>
              </div>
            </div>

            <!-- Processing Status -->
            <div id="processingStatus" style="display: none;">
              <div style="text-align: center; padding: 2rem;">
                <div class="spinner"></div>
                <p style="margin-top: 1rem;">Processing PDF... This may take a moment.</p>
                <div id="processingSteps" style="margin-top: 1rem; text-align: left; font-size: 0.875rem;"></div>
              </div>
            </div>

            <div class="form-actions">
              <button type="submit" class="btn-primary" id="createSessionBtn">Create Session</button>
            </div>
          </form>
        </div>

        <!-- Sessions Display -->
        <div class="sessions-display">
          <div class="sessions-section">
            <h2>Upcoming Sessions</h2>
            <div id="upcomingSessions" class="sessions-list"></div>
          </div>

          <div class="sessions-section">
            <h2>Live Sessions</h2>
            <div id="liveSessions" class="sessions-list"></div>
          </div>

          <div class="sessions-section">
            <div style="display: flex; justify-content: space-between; align-items: center;">
              <h2>Completed Sessions</h2>
              <button class="btn-sm btn-danger" id="clearCompletedBtn" onclick="clearCompletedSessionsTeacher('${classId}')">
                Clear All Completed
              </button>
            </div>
            <div id="completedSessions" class="sessions-list"></div>
          </div>
        </div>
      </div>
    </div>
  `;

  // Setup form handlers
  setupSessionForm(container, classId);
  setupFileUpload(container);

  // Populate session lists
  updateSessionLists(container, classId);

  // Start auto-refresh polling (every 30 seconds)
  startTeacherClassPolling(container, classId);
}

function setupSessionForm(container, classId) {
  const form = container.querySelector('#sessionForm');

  form.addEventListener('submit', async (e) => {
    e.preventDefault();

    // Get form values
    const title = form.querySelector('#sessionTitle').value;
    const date = form.querySelector('#sessionDate').value;
    const time = form.querySelector('#sessionTime').value;
    const duration = form.querySelector('#sessionDuration').value || 45;
    const notes = form.querySelector('#sessionNotes').value;

    if (!title || !date || !time) {
      showToast('error', 'Missing Fields', 'Please fill in all required fields');
      return;
    }

    // PDF is required
    if (!processingFile) {
      showToast('error', 'PDF Required', 'Please upload a PDF file for teaching');
      return;
    }

    const createBtn = form.querySelector('#createSessionBtn');
    createBtn.disabled = true;
    createBtn.textContent = 'Creating...';

    const processingStatus = container.querySelector('#processingStatus');
    const processingSteps = container.querySelector('#processingSteps');
    processingStatus.style.display = 'block';
    processingSteps.innerHTML = '<p>Uploading PDF and creating session...</p>';

    try {
      // Create session via backend API with PDF upload
      const cls = DataService.getClass(classId);
      const session = await DataService.createSession({
        title,
        classId,
        className: cls.name,
        teacherId: appState.user.id,
        teacherName: appState.user.displayName,
        scheduledDate: date,
        scheduledTime: time,
        durationMinutes: parseInt(duration),
        notes
      }, processingFile);

      processingStatus.style.display = 'none';
      showToast('success', 'Session Created', `"${title}" has been scheduled for ${date} at ${time}`);

      // Reset form
      form.reset();
      processingFile = null;
      resetFileUpload();

      // Refresh session lists
      updateSessionLists(container, classId);

    } catch (error) {
      console.error('[TeacherClassView] Session creation error:', error);
      processingStatus.style.display = 'none';
      showToast('error', 'Error', error.message || 'Failed to create session');
    } finally {
      createBtn.disabled = false;
      createBtn.textContent = 'Create Session';
    }
  });
}

function setupFileUpload(container) {
  const uploadZone = container.querySelector('#uploadZone');
  const fileInput = container.querySelector('#fileInput');
  const fileInfo = container.querySelector('#fileInfo');

  uploadZone.addEventListener('click', () => fileInput.click());

  uploadZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadZone.style.borderColor = 'var(--primary-color)';
    uploadZone.style.background = 'rgba(102, 126, 234, 0.05)';
  });

  uploadZone.addEventListener('dragleave', () => {
    uploadZone.style.borderColor = 'var(--primary-color)';
    uploadZone.style.background = '';
  });

  uploadZone.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadZone.style.borderColor = 'var(--primary-color)';
    uploadZone.style.background = '';

    const files = e.dataTransfer.files;
    if (files.length && files[0].type === 'application/pdf') {
      handleFileSelected(files[0], container);
    } else {
      showToast('error', 'Invalid File', 'Please upload a PDF file');
    }
  });

  fileInput.addEventListener('change', (e) => {
    if (e.target.files.length) {
      handleFileSelected(e.target.files[0], container);
    }
  });
}

function handleFileSelected(file, container) {
  processingFile = file;
  const fileInfo = container.querySelector('#fileInfo');
  const selectedFileName = container.querySelector('#selectedFileName');
  selectedFileName.textContent = file.name;
  fileInfo.style.display = 'block';
}

function resetFileUpload() {
  processingFile = null;
  const fileInput = document.querySelector('#fileInput');
  if (fileInput) fileInput.value = '';
  const fileInfo = document.querySelector('#fileInfo');
  if (fileInfo) fileInfo.style.display = 'none';
}

// PDF processing is now handled by the backend API in DataService.createSession()
// No separate processing step needed

function updateSessionLists(container, classId) {
  const classSessions = getClassSessions(classId);

  const upcoming = classSessions.filter(s => s.status === 'upcoming');
  const live = classSessions.filter(s => s.status === 'live');
  const completed = classSessions.filter(s => s.status === 'completed');

  // Populate upcoming
  renderSessionList(container, '#upcomingSessions', upcoming, classId);

  // Populate live
  renderSessionList(container, '#liveSessions', live, classId);

  // Populate completed
  renderSessionList(container, '#completedSessions', completed, classId);
}

function renderSessionList(container, selector, sessions, classId) {
  const el = container.querySelector(selector);

  if (sessions.length === 0) {
    el.innerHTML = '<p style="color: var(--text-secondary); padding: 1rem;">No sessions in this category</p>';
    return;
  }

  let html = '';
  sessions.forEach(session => {
    const badge = createSessionBadgeHTML(session.status);
    html += `
      <div class="session-item">
        <div class="session-item-header">
          <h4>${session.title}</h4>
          ${badge}
        </div>
        <div class="session-item-meta">
          <span>📅 ${session.scheduledDate}</span>
          <span>🕐 ${session.scheduledTime}</span>
          <span>⏱️ ${session.durationMinutes || 45} min</span>
        </div>
        ${session.notes ? `<p style="font-size: 0.875rem; color: var(--text-secondary); margin-top: 0.5rem;">${session.notes}</p>` : ''}
        <div class="session-item-actions">
          ${session.status === 'upcoming' || session.status === 'preparing' ? `
            <button class="btn-sm btn-danger" onclick="cancelSessionTeacher('${session.id}')">Cancel</button>
          ` : ''}
          ${session.status === 'live' ? `
            <button class="btn-sm btn-primary" onclick="Router.navigate(\'#live/${session.id}\')">Enter Session</button>
          ` : ''}
          ${session.status === 'completed' ? `
            <button class="btn-sm btn-danger" onclick="deleteSessionTeacher('${session.id}')">Delete</button>
          ` : ''}
          <button class="btn-sm" onclick="viewSessionDetails('${session.id}')">Details</button>
        </div>
      </div>
    `;
  });

  el.innerHTML = html;
}

function createSessionBadgeHTML(status) {
  const badges = {
    'live': '<span class="badge badge-live">🔴 Live</span>',
    'preparing': '<span class="badge badge-upcoming">⏳ Preparing</span>',
    'upcoming': '<span class="badge badge-upcoming">⏰ Upcoming</span>',
    'completed': '<span class="badge badge-completed">✓ Completed</span>',
    'cancelled': '<span class="badge" style="background: #6b7280;">✕ Cancelled</span>'
  };
  return badges[status] || `<span class="badge">${status}</span>`;
}

// Global reference for file processing
let processingFile = null;

// Auto-refresh state
let teacherClassPollingInterval = null;

/**
 * Start polling for session updates
 */
function startTeacherClassPolling(container, classId) {
  // Clear any existing interval
  if (teacherClassPollingInterval) {
    clearInterval(teacherClassPollingInterval);
  }

  // Poll every 30 seconds
  teacherClassPollingInterval = setInterval(async () => {
    // Only refresh if still on this class workspace
    if (Router.currentRoute === 'teacher-class' && Router.currentHash.includes(classId)) {
      console.log('[TeacherClassView] Auto-refreshing sessions from backend...');
      // Sync with backend first
      try {
        await DataService.syncSessions();
      } catch (e) {
        console.warn('[TeacherClassView] Backend sync failed, using cached data');
      }
      // Then update UI
      updateSessionLists(container, classId);
    } else {
      // Stop polling if navigated away
      clearInterval(teacherClassPollingInterval);
      teacherClassPollingInterval = null;
    }
  }, 30000); // 30 seconds
}

function editSession(sessionId) {
  alert('Edit session feature coming soon');
}

async function deleteSessionConfirm(sessionId) {
  const session = DataService.getSession(sessionId);
  if (!session) return;

  if (confirm(`Delete session "${session.title}"?\n\nThis action cannot be undone.`)) {
    try {
      await DataService.deleteSessionFromBackend(sessionId);
      showToast('success', 'Deleted', `Session "${session.title}" has been deleted`);
    } catch (e) {
      showToast('error', 'Error', 'Failed to delete session from server');
    }

    // Refresh the current view
    const container = document.getElementById('mainContent');
    const classId = session.classId;
    if (container && classId) {
      updateSessionLists(container, classId);
    }
  }
}

function viewSessionDetails(sessionId) {
  Router.navigate(`#session/${sessionId}`);
}

// Cancel session (teacher)
async function cancelSessionTeacher(sessionId) {
  const session = DataService.getSession(sessionId);
  if (!session) return;

  if (!confirm(`Cancel session "${session.title}"?\n\nThis cannot be undone.`)) return;

  try {
    const response = await fetch(`/api/sessions/${sessionId}/cancel`, {
      method: 'POST'
    });

    if (response.ok) {
      // Update local state
      appState.sessions = appState.sessions.filter(s => s.id !== sessionId);
      storageService.saveSessions(appState.sessions);
      showToast('success', 'Cancelled', `Session "${session.title}" has been cancelled`);

      // Refresh the view
      const container = document.getElementById('mainContent');
      if (container) {
        updateSessionLists(container, session.classId);
      }
    } else {
      const data = await response.json();
      showToast('error', 'Error', data.message || 'Failed to cancel session');
    }
  } catch (e) {
    console.error('Cancel session error:', e);
    showToast('error', 'Error', 'Failed to cancel session');
  }
}

// Delete single completed session (teacher)
async function deleteSessionTeacher(sessionId) {
  const session = DataService.getSession(sessionId);
  if (!session) return;

  if (!confirm(`Delete session "${session.title}"?\n\nThis cannot be undone.`)) return;

  try {
    await DataService.deleteSessionFromBackend(sessionId);
    showToast('success', 'Deleted', `Session "${session.title}" has been deleted`);

    // Refresh the current view
    const container = document.getElementById('mainContent');
    if (container && session.classId) {
      updateSessionLists(container, session.classId);
    }
  } catch (e) {
    console.error('Delete session error:', e);
    showToast('error', 'Error', 'Failed to delete session from server');
  }
}

// Clear completed sessions (teacher)
async function clearCompletedSessionsTeacher(classId) {
  const completed = appState.sessions.filter(s => s.classId === classId && s.status === 'completed');

  if (completed.length === 0) {
    showToast('info', 'No Sessions', 'No completed sessions to clear');
    return;
  }

  if (!confirm(`Clear ${completed.length} completed session(s)?\n\nThis cannot be undone.`)) return;

  console.log('[TeacherClassView] Clearing completed sessions for class:', classId);

  try {
    const requestBody = { classId, role: 'teacher' };
    console.log('[TeacherClassView] Request body:', requestBody);

    const response = await fetch('/api/sessions/clear-completed', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(requestBody)
    });

    console.log('[TeacherClassView] Response status:', response.status, response.statusText);
    console.log('[TeacherClassView] Response headers:', {
      contentType: response.headers.get('content-type'),
      cors: response.headers.get('access-control-allow-origin')
    });

    // Read response as text first for better error handling
    const responseText = await response.text();
    console.log('[TeacherClassView] Raw response (first 500 chars):', responseText.substring(0, 500));

    // Try to parse as JSON
    let data;
    try {
      data = JSON.parse(responseText);
      console.log('[TeacherClassView] Parsed JSON:', data);
    } catch (parseError) {
      console.error('[TeacherClassView] JSON parse failed:', parseError);
      console.error('[TeacherClassView] Response was not valid JSON');
      throw new Error(`Server returned invalid JSON. Status: ${response.status}. Response: ${responseText.substring(0, 200)}`);
    }

    if (response.ok && data.success) {
      // Update local state
      appState.sessions = appState.sessions.filter(s => !(s.classId === classId && s.status === 'completed'));
      storageService.saveSessions(appState.sessions);
      showToast('success', 'Cleared', `${data.deleted_count || completed.length} completed sessions cleared`);

      // Refresh the view
      const container = document.getElementById('mainContent');
      if (container) {
        updateSessionLists(container, classId);
      }
    } else {
      const errorMsg = data.message || data.error || 'Failed to clear sessions';
      console.error('[TeacherClassView] Clear sessions failed:', errorMsg, data);
      showToast('error', 'Error', errorMsg);
    }
  } catch (e) {
    console.error('[TeacherClassView] Clear sessions error:', e);
    showToast('error', 'Network Error', `Could not clear sessions: ${e.message || 'Server unreachable'}`);
  }
}

// Export
if (typeof module !== 'undefined' && module.exports) {
  module.exports = renderTeacherClassView;
}
