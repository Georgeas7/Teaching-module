// ===================================
// CLASS DASHBOARD VIEW (Student-Facing)
// ===================================

function renderClassView(container) {
  const classId = appState.user.classId;
  const cls = DataService.getClass(classId);

  if (!cls) {
    container.innerHTML = `
      <div class="empty-state">
        <h3>Class Not Found</h3>
        <p>Your class information is not available.</p>
      </div>
    `;
    return;
  }

  container.innerHTML = `
    <div class="class-dashboard">
      <div class="dashboard-header">
        <h1>${cls.name}</h1>
        <p>Grade ${cls.grade} • ${cls.students} Students</p>
      </div>

      <div class="dashboard-content">
        <!-- Live Classes Section -->
        <section class="dashboard-section">
          <h2>🔴 Live Classes</h2>
          <div id="liveSessions" class="sessions-grid"></div>
        </section>

        <!-- Upcoming Classes Section -->
        <section class="dashboard-section">
          <h2>⏰ Upcoming Classes</h2>
          <div id="upcomingSessions" class="sessions-grid"></div>
        </section>

        <!-- Completed Classes Section -->
        <section class="dashboard-section">
          <h2>✓ Completed Classes</h2>
          <div id="completedSessions" class="sessions-grid"></div>
        </section>
      </div>
    </div>
  `;

  // Populate session lists
  updateClassSessionLists(container, classId);

  // Start auto-refresh polling (every 30 seconds)
  startClassDashboardPolling(container, classId);
}

function updateClassSessionLists(container, classId) {
  const classSessions = getClassSessions(classId);

  const live = classSessions.filter(s => s.status === 'live');
  const upcoming = classSessions.filter(s => s.status === 'upcoming');
  const completed = classSessions.filter(s => s.status === 'completed');

  renderClassSessionGrid(container, '#liveSessions', live);
  renderClassSessionGrid(container, '#upcomingSessions', upcoming);
  renderClassSessionGrid(container, '#completedSessions', completed);
}

function renderClassSessionGrid(container, selector, sessions) {
  const el = container.querySelector(selector);

  if (sessions.length === 0) {
    el.innerHTML = `
      <div style="grid-column: 1 / -1; padding: 2rem; text-align: center; color: var(--text-secondary);">
        <p>No sessions in this category</p>
      </div>
    `;
    return;
  }

  let html = '';
  sessions.forEach(session => {
    const isLive = session.status === 'live';
    html += `
      <div class="class-session-card ${isLive ? 'live' : ''}">
        <div class="session-card-header">
          <h3>${session.title}</h3>
          <span class="badge badge-${session.status}">${session.status === 'live' ? '🔴 Live' : session.status === 'upcoming' ? '⏰ Upcoming' : '✓ Completed'}</span>
        </div>

        <div class="session-card-body">
          <p><strong>Teacher:</strong> ${session.teacherName}</p>
          <p><strong>Date:</strong> ${session.scheduledDate}</p>
          <p><strong>Time:</strong> ${session.scheduledTime}</p>
          ${session.notes ? `<p><strong>About:</strong> ${session.notes}</p>` : ''}
        </div>

        <div class="session-card-footer">
          ${isLive ? `
            <button class="btn-primary" onclick="Router.navigate(\'#live/${session.id}\')">
              📺 Enter Class
            </button>
          ` : session.status === 'upcoming' ? `
            <p style="color: var(--text-secondary); font-size: 0.875rem;">Starts at ${session.scheduledTime}</p>
          ` : `
            <p style="color: var(--text-secondary); font-size: 0.875rem;">Ended on ${session.scheduledDate}</p>
          `}
        </div>
      </div>
    `;
  });

  el.innerHTML = html;
}

// Auto-refresh state
let classPollingInterval = null;
let lastLiveSessionId = null;

/**
 * Start polling for session updates (auto-refresh + auto-navigate)
 * OPTIMIZED: Slower polling, stops when live session detected
 */
function startClassDashboardPolling(container, classId) {
  // Clear any existing interval
  stopClassDashboardPolling();

  // Initial check
  checkForLiveSessionAndNavigate(classId);

  // Poll every 10 seconds (REDUCED from 3s to prevent overload)
  // Stops automatically when live session is detected
  classPollingInterval = setInterval(async () => {
    // Stop polling if navigated away from class dashboard
    if (Router.currentRoute !== 'class') {
      console.log('[ClassView] Route changed, stopping polling');
      stopClassDashboardPolling();
      return;
    }

    console.log('[ClassView] Polling for session updates...');

    // Sync with backend (fetch only, don't re-render yet)
    try {
      await DataService.syncSessions();
    } catch (e) {
      console.warn('[ClassView] Backend sync failed, using cached data');
    }

    // Check if live session exists
    const classSessions = getClassSessions(classId);
    const liveSessions = classSessions.filter(s => s.status === 'live');

    if (liveSessions.length > 0) {
      // STOP polling immediately - live session detected!
      console.log('[ClassView] Live session detected, stopping polling');
      stopClassDashboardPolling();

      // Navigate to live session (will be handled by checkForLiveSessionAndNavigate)
      checkForLiveSessionAndNavigate(classId);
    } else {
      // Only update UI if no live sessions (avoids unnecessary re-renders)
      updateClassSessionLists(container, classId);
    }
  }, 10000); // 10 seconds - reduced polling frequency
}

/**
 * Stop class dashboard polling
 */
function stopClassDashboardPolling() {
  if (classPollingInterval) {
    clearInterval(classPollingInterval);
    classPollingInterval = null;
    console.log('[ClassView] Polling stopped');
  }
}

/**
 * Check if a live session exists and auto-navigate
 * FIXED: Stops polling before navigation
 */
function checkForLiveSessionAndNavigate(classId) {
  const classSessions = getClassSessions(classId);
  const liveSessions = classSessions.filter(s => s.status === 'live');

  if (liveSessions.length > 0) {
    const liveSession = liveSessions[0]; // Take first live session

    // Only navigate if it's a NEW live session (not already navigated)
    if (liveSession.id !== lastLiveSessionId) {
      lastLiveSessionId = liveSession.id;
      console.log(`[ClassView] Auto-navigating to live session: ${liveSession.title}`);

      // CRITICAL: Stop polling BEFORE navigation
      stopClassDashboardPolling();

      showToast('info', 'Class Started!', `"${liveSession.title}" is now live`);

      // Auto-navigate to live session
      setTimeout(() => {
        Router.navigate(`#live/${liveSession.id}`);
      }, 1500); // Small delay to show toast
    }
  } else {
    // Reset tracking if no live sessions
    lastLiveSessionId = null;
  }
}

// Export
if (typeof module !== 'undefined' && module.exports) {
  module.exports = renderClassView;
}
