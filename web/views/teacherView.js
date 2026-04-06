// ===================================
// TEACHER DASHBOARD VIEW
// ===================================

function renderTeacherView(container) {
  container.innerHTML = `
    <div class="teacher-home">
      <div class="section-header">
        <h1>My Classes</h1>
        <p>Select a class to manage sessions</p>
      </div>

      <div class="classes-grid" id="classesContainer">
        <!-- Populated by JavaScript -->
      </div>
    </div>
  `;

  const classesContainer = container.querySelector('#classesContainer');
  const visibleClasses = getVisibleClasses();

  if (visibleClasses.length === 0) {
    classesContainer.innerHTML = `
      <div class="empty-state">
        <div class="empty-icon">📭</div>
        <h3>No Classes Assigned</h3>
        <p>You don't have any classes assigned yet. Contact an administrator.</p>
      </div>
    `;
    return;
  }

  let html = '';
  visibleClasses.forEach(cls => {
    const classSessions = getClassSessions(cls.id);
    const liveSessions = classSessions.filter(s => s.status === 'live').length;
    const upcomingSessions = classSessions.filter(s => s.status === 'upcoming').length;
    const studentCount = getClassStudents(cls.id).length;

    html += `
      <div class="class-card clickable" onclick="Router.navigate('#teacher-class/${cls.id}')">
        <div class="class-card-content">
          <h2 class="class-name">${cls.name}</h2>
          <div class="class-card-stats">
            <div class="stat">
              <span class="label">Students</span>
              <span class="value">${studentCount}</span>
            </div>
            <div class="stat">
              <span class="label">Active Sessions</span>
              <span class="value">${liveSessions}</span>
            </div>
            <div class="stat">
              <span class="label">Upcoming</span>
              <span class="value">${upcomingSessions}</span>
            </div>
          </div>
        </div>
        <button class="btn-primary" onclick="event.stopPropagation(); Router.navigate('#teacher-class/${cls.id}')">
          Open Workspace
        </button>
      </div>
    `;
  });

  classesContainer.innerHTML = html;

  // Start auto-refresh polling
  startTeacherDashboardPolling(container);
}

// Auto-refresh state
let teacherDashboardPollingInterval = null;

/**
 * Start polling for dashboard updates
 */
function startTeacherDashboardPolling(container) {
  // Clear any existing interval
  if (teacherDashboardPollingInterval) {
    clearInterval(teacherDashboardPollingInterval);
  }

  // Poll every 30 seconds
  teacherDashboardPollingInterval = setInterval(() => {
    // Only refresh if still on teacher dashboard
    if (Router.currentRoute === 'teacher') {
      console.log('[TeacherView] Auto-refreshing dashboard...');
      renderTeacherView(container);
    } else {
      // Stop polling if navigated away
      clearInterval(teacherDashboardPollingInterval);
      teacherDashboardPollingInterval = null;
    }
  }, 30000); // 30 seconds
}

// Export
if (typeof module !== 'undefined' && module.exports) {
  module.exports = renderTeacherView;
}
