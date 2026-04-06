// ===================================
// SENKU SaaS PLATFORM - MAIN APP
// ===================================

/**
 * Application initialization and coordination.
 * Handles routing, navbar, and session lifecycle.
 *
 * LOCAL MODE:
 * - Sessions are stored in localStorage (mock data)
 * - Scheduler automatically updates session statuses based on scheduled times
 * - No backend required (ready for backend integration later)
 */

// Initialize everything when DOM is ready
document.addEventListener('DOMContentLoaded', async () => {
  console.log('[App] Initializing Senku SaaS Platform');

  // 1. Initialize state from localStorage (for user session persistence)
  initializeState();
  console.log('[App] State initialized', {
    isLoggedIn: appState.isLoggedIn,
    role: appState.role,
    user: appState.user.displayName
  });

  // 2. Initialize local seed data (classes, teachers, students)
  DataService.initializeSeedData();

  // 3. Load sessions from localStorage
  console.log(`[App] Loaded ${appState.sessions.length} sessions from localStorage`);

  // 4. Register all routes with Router
  registerRoutes();

  // 5. Render navbar
  renderNavbar();

  // 6. Initialize router
  Router.init();

  // 7. Start scheduler if authenticated (for auto status updates)
  if (appState.isLoggedIn) {
    SchedulerService.start();
  }

  console.log('[App] Initialization complete (LOCAL MODE)');
});

/**
 * Check if backend is online
 */
async function checkBackendStatus() {
  try {
    const response = await fetch('/api/status');
    if (response.ok) {
      const data = await response.json();
      setBackendOnline(true);
      console.log('[App] Backend online:', data);
    } else {
      setBackendOnline(false);
    }
  } catch (e) {
    setBackendOnline(false);
    console.warn('[App] Backend offline');
  }
}

/**
 * Register all routes with the router
 */
function registerRoutes() {
  Router.register('role-select', renderRoleSelectionView, ['public'], 'Select Role');
  Router.register('login', renderLoginView, ['public'], 'Sign In');
  Router.register('admin', renderAdminView, ['admin'], 'Admin Dashboard');
  Router.register('admin-class', renderAdminClassView, ['admin'], 'Class Management');
  Router.register('admin-sessions', renderAdminSessionsView, ['admin'], 'Class Sessions');
  Router.register('teacher', renderTeacherView, ['teacher'], 'Teacher Dashboard');
  Router.register('teacher-class', renderTeacherClassView, ['teacher'], 'Class Workspace');
  Router.register('teacher-class-students', renderTeacherViewStudentsView, ['teacher'], 'Class Students');
  Router.register('teacher-profile', renderTeacherProfileView, ['teacher'], 'Profile');
  Router.register('class', renderClassView, ['class'], 'Class Dashboard');
  Router.register('live', renderLiveSessionView, ['teacher', 'class'], 'Live Session');
  Router.register('session', renderSessionDetailView, ['admin', 'teacher', 'class'], 'Session Details');
}

/**
 * Render the navbar
 */
function renderNavbar() {
  const navbarContainer = document.getElementById('navbarContainer');
  const navbar = createNavbar();
  navbarContainer.appendChild(navbar);
}

/**
 * Placeholder for session detail view
 */
function renderSessionDetailView(container, params) {
  const sessionId = params.id;
  const session = DataService.getSession(sessionId);

  if (!session) {
    container.innerHTML = '<div class="empty-state"><h3>Session Not Found</h3></div>';
    return;
  }

  const hasPdf = session.pdfHash ? '✅ PDF processed' : '❌ No PDF';

  container.innerHTML = `
    <div style="padding: 2rem;">
      <button class="btn-secondary" onclick="history.back()">← Back</button>
      <h1>${session.title}</h1>
      <p><strong>Class:</strong> ${session.className}</p>
      <p><strong>Teacher:</strong> ${session.teacherName}</p>
      <p><strong>Date:</strong> ${session.scheduledDate} at ${session.scheduledTime}</p>
      <p><strong>Duration:</strong> ${session.durationMinutes || 45} minutes</p>
      <p><strong>Status:</strong> <span class="badge badge-${session.status}">${session.status}</span></p>
      <p><strong>PDF:</strong> ${hasPdf}</p>
      <p><strong>Notes:</strong> ${session.notes || 'None'}</p>
      ${session.status === 'live' ? `
        <div style="margin-top: 2rem;">
          <button class="btn-primary" onclick="Router.navigate('#live/${session.id}')">
            🔴 Enter Live Session
          </button>
        </div>
      ` : ''}
    </div>
  `;
}

/**
 * Toast notification system
 */
function showToast(type, title, message) {
  const container = document.getElementById('toastContainer');

  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.innerHTML = `
    <div class="toast-title">${title}</div>
    <div class="toast-message">${message}</div>
  `;

  container.appendChild(toast);

  // Auto-remove after 5 seconds
  setTimeout(() => {
    toast.classList.add('removing');
    setTimeout(() => toast.remove(), 300);
  }, 5000);
}

/**
 * Login redirect handler (for navbar logout)
 */
window.performLogout = function() {
  logout();
  SchedulerService.stop();
  Router.navigate('#role-select');
};

// Expose cleanup
window.cleanup = function() {
  SchedulerService.stop();
};
