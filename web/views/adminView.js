// ===================================
// ADMIN DASHBOARD VIEW
// ===================================

function renderAdminView(container) {
  container.innerHTML = `
    <div class="admin-container">
      <div class="section-header">
        <h1>Admin Dashboard</h1>
        <p>Platform management and overview</p>
      </div>

      <!-- Overview Statistics -->
      <div class="stats-grid" id="statsGrid">
        <!-- Populated by JavaScript -->
      </div>

      <!-- Main Content Tabs -->
      <div class="admin-tabs">
        <div class="tab-buttons">
          <button class="tab-btn active" data-tab="overview">Overview</button>
          <button class="tab-btn" data-tab="teachers">Teachers</button>
          <button class="tab-btn" data-tab="classes">Classes</button>
          <button class="tab-btn" data-tab="sessions">Sessions</button>
        </div>

        <!-- Overview Tab -->
        <div class="tab-content active" id="overview-tab">
          <h2>Platform Overview</h2>
          <div class="overview-grid">
            <div id="overviewContent"></div>
          </div>
        </div>

        <!-- Teachers Tab -->
        <div class="tab-content" id="teachers-tab">
          <div class="section-actions">
            <h2>Teachers</h2>
            <button class="btn-primary" id="addTeacherBtn">+ Add Teacher</button>
          </div>
          <div id="teachersContent"></div>
        </div>

        <!-- Classes Tab -->
        <div class="tab-content" id="classes-tab">
          <div class="section-actions">
            <h2>Classes</h2>
            <button class="btn-primary" id="addClassBtn">+ Add Class</button>
          </div>
          <div id="classesContent"></div>
        </div>

        <!-- Sessions Tab -->
        <div class="tab-content" id="sessions-tab">
          <div class="section-actions">
            <h2>All Sessions</h2>
            <div class="filter-group">
              <select id="sessionStatusFilter" style="padding: 0.5rem;">
                <option value="">All Status</option>
                <option value="upcoming">Upcoming</option>
                <option value="live">Live</option>
                <option value="completed">Completed</option>
                <option value="cancelled">Cancelled</option>
              </select>
            </div>
          </div>
          <div id="sessionsContent"></div>
        </div>
      </div>
    </div>
  `;

  // Populate stats
  populateStats(container);

  // Populate content
  populateOverview(container);
  populateTeachers(container);
  populateClasses(container);
  populateSessions(container);

  // Tab switching
  container.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const tabName = btn.getAttribute('data-tab');
      switchTab(container, tabName);
    });
  });

  // Session status filter
  const filterSelect = container.querySelector('#sessionStatusFilter');
  if (filterSelect) {
    filterSelect.addEventListener('change', () => {
      populateSessions(container);
    });
  }

  // Add buttons
  container.querySelector('#addTeacherBtn')?.addEventListener('click', () => showAddTeacherModal(container));
  container.querySelector('#addClassBtn')?.addEventListener('click', () => showAddClassModal(container));
}

function populateStats(container) {
  const statsGrid = container.querySelector('#statsGrid');
  const liveSessions = getLiveSessions().length;
  const upcomingSessions = getUpcomingSessions().length;
  const completedSessions = getCompletedSessions().length;

  const stats = [
    { label: 'Total Teachers', value: appState.teachers.length, icon: '👨‍🏫' },
    { label: 'Total Classes', value: appState.classes.length, icon: '🏫' },
    { label: 'Total Sessions', value: appState.sessions.length, icon: '📚' },
    { label: 'Live Sessions', value: liveSessions, icon: '🔴' },
    { label: 'Upcoming Sessions', value: upcomingSessions, icon: '⏰' },
    { label: 'Completed Sessions', value: completedSessions, icon: '✓' }
  ];

  statsGrid.innerHTML = stats.map(stat => `
    <div class="stat-card">
      <div class="stat-icon">${stat.icon}</div>
      <div class="stat-content">
        <div class="stat-label">${stat.label}</div>
        <div class="stat-value">${stat.value}</div>
      </div>
    </div>
  `).join('');
}

function populateOverview(container) {
  const content = container.querySelector('#overviewContent');

  const liveSessions = getLiveSessions();
  const upcomingSessions = getUpcomingSessions().slice(0, 5);

  let html = '';

  // Live Sessions
  if (liveSessions.length > 0) {
    html += `
      <div class="overview-section">
        <h3>🔴 Live Sessions</h3>
        <div class="sessions-list">
    `;
    liveSessions.forEach(session => {
      html += `
        <div class="session-item">
          <div class="session-info">
            <h4>${session.title}</h4>
            <p>${session.className} • ${session.teacherName}</p>
          </div>
          <div class="session-meta">
            <span>${session.scheduledTime}</span>
            <span class="badge badge-live">🔴 Live</span>
          </div>
        </div>
      `;
    });
    html += '</div></div>';
  }

  // Upcoming Sessions
  if (upcomingSessions.length > 0) {
    html += `
      <div class="overview-section">
        <h3>⏰ Upcoming Sessions</h3>
        <div class="sessions-list">
    `;
    upcomingSessions.forEach(session => {
      html += `
        <div class="session-item">
          <div class="session-info">
            <h4>${session.title}</h4>
            <p>${session.className} • ${session.teacherName}</p>
          </div>
          <div class="session-meta">
            <span>${session.scheduledDate} ${session.scheduledTime}</span>
            <span class="badge badge-upcoming">⏰ Upcoming</span>
          </div>
        </div>
      `;
    });
    html += '</div></div>';
  }

  if (liveSessions.length === 0 && upcomingSessions.length === 0) {
    html = '<p style="color: var(--text-secondary); padding: 2rem;">No active or upcoming sessions</p>';
  }

  content.innerHTML = html;
}

function populateTeachers(container) {
  const content = container.querySelector('#teachersContent');

  if (appState.teachers.length === 0) {
    content.innerHTML = '<p style="color: var(--text-secondary); padding: 2rem;">No teachers yet</p>';
    return;
  }

  let html = '<div class="teachers-grid">';
  appState.teachers.forEach(teacher => {
    const classNames = teacher.assignedClasses.map(cId => {
      const cls = appState.classes.find(c => c.id === cId);
      return cls ? cls.name : cId;
    }).join(', ') || 'None assigned';

    html += `
      <div class="teacher-card">
        <div class="teacher-header">
          <h3>${teacher.name}</h3>
          <div class="teacher-actions">
            <button class="btn-sm btn-secondary" onclick="window.editTeacher('${teacher.id}')">Edit</button>
            <button class="btn-sm" onclick="window.resetTeacherPassword('${teacher.id}')">Reset Password</button>
            <button class="btn-sm btn-danger" onclick="deleteTeacherConfirm('${teacher.id}')">Delete</button>
          </div>
        </div>
        <div class="teacher-info">
          <p><strong>Email:</strong> ${teacher.email}</p>
          <p><strong>Classes:</strong> ${classNames}</p>
        </div>
      </div>
    `;
  });
  html += '</div>';

  content.innerHTML = html;
}

function populateClasses(container) {
  const content = container.querySelector('#classesContent');

  if (appState.classes.length === 0) {
    content.innerHTML = '<p style="color: var(--text-secondary); padding: 2rem;">No classes yet</p>';
    return;
  }

  let html = '<div class="classes-grid">';
  appState.classes.forEach(cls => {
    // Get actual student count from students array
    const studentCount = (appState.students || []).filter(s => s.classId === cls.id).length;
    const sessionCount = appState.sessions.filter(s => s.classId === cls.id).length;

    html += `
      <div class="class-card" onclick="window.navigateToClassStudents('${cls.id}')" style="cursor: pointer;">
        <div class="class-card-content">
          <h3>${cls.name}</h3>
          <p class="student-count">${studentCount} student${studentCount !== 1 ? 's' : ''} • ${sessionCount} session${sessionCount !== 1 ? 's' : ''}</p>
        </div>
      </div>
    `;
  });
  html += '</div>';

  content.innerHTML = html;
}

// Navigate to class student management page
window.navigateToClassStudents = function(classId) {
  window.location.hash = `#admin-class/${classId}`;
  Router.navigate(`#admin-class/${classId}`);
};

// Navigate to class sessions page
window.navigateToClassSessions = function(classId) {
  window.location.hash = `#admin-class/${classId}/sessions`;
  Router.navigate(`#admin-class/${classId}/sessions`);
};

function populateSessions(container) {
  const content = container.querySelector('#sessionsContent');
  const filterValue = container.querySelector('#sessionStatusFilter')?.value || '';

  let sessions = appState.sessions;
  if (filterValue) {
    sessions = sessions.filter(s => s.status === filterValue);
  }

  if (sessions.length === 0) {
    content.innerHTML = '<p style="color: var(--text-secondary); padding: 2rem;">No sessions found</p>';
    return;
  }

  let html = `
    <table class="data-table">
      <thead>
        <tr>
          <th>Title</th>
          <th>Class</th>
          <th>Teacher</th>
          <th>Date</th>
          <th>Status</th>
          <th>Actions</th>
        </tr>
      </thead>
      <tbody>
  `;

  sessions.forEach(session => {
    const badge = createBadgeHTML(session.status);
    html += `
      <tr>
        <td>${session.title}</td>
        <td>${session.className}</td>
        <td>${session.teacherName}</td>
        <td>${session.scheduledDate} ${session.scheduledTime}</td>
        <td>${badge}</td>
        <td>
          <button class="btn-sm" onclick="viewSession('${session.id}')">View</button>
          <button class="btn-sm btn-danger" onclick="deleteSessionConfirm('${session.id}')">Delete</button>
        </td>
      </tr>
    `;
  });

  html += '</tbody></table>';
  content.innerHTML = html;
}

function switchTab(container, tabName) {
  // Hide all tabs
  container.querySelectorAll('.tab-content').forEach(tab => {
    tab.classList.remove('active');
  });

  // Remove active from buttons
  container.querySelectorAll('.tab-btn').forEach(btn => {
    btn.classList.remove('active');
  });

  // Show selected tab
  const tab = container.querySelector(`#${tabName}-tab`);
  if (tab) tab.classList.add('active');

  // Highlight button
  const btn = container.querySelector(`.tab-btn[data-tab="${tabName}"]`);
  if (btn) btn.classList.add('active');
}

function createBadgeHTML(status) {
  const badges = {
    'live': '<span class="badge badge-live">🔴 Live</span>',
    'upcoming': '<span class="badge badge-upcoming">⏰ Upcoming</span>',
    'completed': '<span class="badge badge-completed">✓ Completed</span>',
    'cancelled': '<span class="badge badge-cancelled">✕ Cancelled</span>'
  };
  return badges[status] || `<span class="badge">${status}</span>`;
}

// View session details
function viewSession(sessionId) {
  window.location.hash = `#session/${sessionId}`;
  Router.navigate(`#session/${sessionId}`);
}

// ==========================
// ADD TEACHER MODAL
// ==========================
function showAddTeacherModal(container) {
  const modalId = 'addTeacherModal';
  const existing = document.getElementById(modalId);
  if (existing) existing.remove();

  const modal = document.createElement('div');
  modal.id = modalId;
  modal.className = 'modal-overlay';
  modal.innerHTML = `
    <div class="modal-container">
      <div class="modal-header">
        <h3>Add New Teacher</h3>
        <button class="modal-close" onclick="document.getElementById('${modalId}').remove()">×</button>
      </div>
      <form id="addTeacherForm" class="modal-body">
        <div class="form-group">
          <label for="teacherName">Teacher Name *</label>
          <input type="text" id="teacherName" required placeholder="e.g., Anita Joseph" />
        </div>
        <div class="form-group">
          <label for="teacherEmail">Email *</label>
          <input type="email" id="teacherEmail" required placeholder="e.g., anita@senku.edu" />
        </div>
        <div class="form-group">
          <label>Assigned Classes</label>
          <div id="classSelection" class="class-selection">
            ${appState.classes.map(cls => `
              <label class="class-checkbox">
                <input type="checkbox" name="assignedClasses" value="${cls.id}" />
                <span>${cls.name}</span>
              </label>
            `).join('')}
            ${appState.classes.length === 0 ? '<p style="color: var(--text-secondary);">No classes available yet</p>' : ''}
          </div>
        </div>
        <div class="form-group">
          <label for="teacherPassword">Initial Password *</label>
          <div style="display: flex; gap: 0.5rem;">
            <input type="text" id="teacherPassword" required placeholder="Enter or generate" />
            <button type="button" class="btn-secondary" id="generatePasswordBtn">Generate</button>
          </div>
          <small style="color: var(--text-secondary);">Teacher can change this after first login</small>
        </div>
      </form>
      <div class="modal-footer">
        <button class="btn-secondary" onclick="document.getElementById('${modalId}').remove()">Cancel</button>
        <button class="btn-primary" id="saveTeacherBtn">Add Teacher</button>
      </div>
    </div>
  `;
  document.body.appendChild(modal);

  modal.querySelector('#generatePasswordBtn').addEventListener('click', () => {
    const password = generateRandomPassword();
    modal.querySelector('#teacherPassword').value = password;
  });

  modal.querySelector('#saveTeacherBtn').addEventListener('click', () => {
    const form = modal.querySelector('#addTeacherForm');
    const name = form.querySelector('#teacherName').value.trim();
    const email = form.querySelector('#teacherEmail').value.trim();
    const password = form.querySelector('#teacherPassword').value.trim();
    const assignedClasses = Array.from(form.querySelectorAll('input[name="assignedClasses"]:checked')).map(cb => cb.value);

    // Validation
    if (!name) {
      showToast('error', 'Validation Error', 'Teacher name is required');
      form.querySelector('#teacherName').focus();
      return;
    }
    if (!email) {
      showToast('error', 'Validation Error', 'Email is required');
      form.querySelector('#teacherEmail').focus();
      return;
    }
    if (!email.includes('@') || !email.includes('.')) {
      showToast('error', 'Validation Error', 'Please enter a valid email address');
      form.querySelector('#teacherEmail').focus();
      return;
    }
    if (!password) {
      showToast('error', 'Validation Error', 'Initial password is required');
      form.querySelector('#teacherPassword').focus();
      return;
    }
    if (password.length < 6) {
      showToast('error', 'Validation Error', 'Password must be at least 6 characters');
      form.querySelector('#teacherPassword').focus();
      return;
    }

    // Check for duplicate email
    const existingTeacher = appState.teachers.find(t => t.email.toLowerCase() === email.toLowerCase());
    if (existingTeacher) {
      showToast('error', 'Validation Error', 'A teacher with this email already exists');
      form.querySelector('#teacherEmail').focus();
      return;
    }

    const teacherId = `teacher-${Date.now()}`;
    const username = email.split('@')[0].toLowerCase().replace(/[^a-z0-9]/g, '');

    setTeacher({
      id: teacherId,
      name,
      email,
      username,
      password,
      assignedClasses,
      createdAt: new Date().toISOString()
    });

    modal.remove();
    showToast('success', 'Success', `Teacher ${name} added successfully`);
    populateTeachers(container);
    populateStats(container);
  });
}

// ==========================
// EDIT TEACHER MODAL
// ==========================
window.editTeacher = function(teacherId) {
  const teacher = appState.teachers.find(t => t.id === teacherId);
  if (!teacher) return;

  const modalId = 'editTeacherModal';
  const existing = document.getElementById(modalId);
  if (existing) existing.remove();

  const modal = document.createElement('div');
  modal.id = modalId;
  modal.className = 'modal-overlay';
  modal.innerHTML = `
    <div class="modal-container">
      <div class="modal-header">
        <h3>Edit Teacher</h3>
        <button class="modal-close" onclick="document.getElementById('${modalId}').remove()">×</button>
      </div>
      <form id="editTeacherForm" class="modal-body">
        <div class="form-group">
          <label for="editTeacherName">Teacher Name *</label>
          <input type="text" id="editTeacherName" required value="${teacher.name}" />
        </div>
        <div class="form-group">
          <label for="editTeacherEmail">Email *</label>
          <input type="email" id="editTeacherEmail" required value="${teacher.email}" />
        </div>
        <div class="form-group">
          <label>Assigned Classes</label>
          <div id="classSelection" class="class-selection">
            ${appState.classes.map(cls => `
              <label class="class-checkbox">
                <input type="checkbox" name="assignedClasses" value="${cls.id}" ${teacher.assignedClasses.includes(cls.id) ? 'checked' : ''} />
                <span>${cls.name}</span>
              </label>
            `).join('')}
          </div>
        </div>
      </form>
      <div class="modal-footer">
        <button class="btn-secondary" onclick="document.getElementById('${modalId}').remove()">Cancel</button>
        <button class="btn-primary" id="updateTeacherBtn">Save Changes</button>
      </div>
    </div>
  `;
  document.body.appendChild(modal);

  modal.querySelector('#updateTeacherBtn').addEventListener('click', () => {
    const form = modal.querySelector('#editTeacherForm');
    const name = form.querySelector('#editTeacherName').value.trim();
    const email = form.querySelector('#editTeacherEmail').value.trim();
    const assignedClasses = Array.from(form.querySelectorAll('input[name="assignedClasses"]:checked')).map(cb => cb.value);

    if (!name) {
      showToast('error', 'Validation Error', 'Teacher name is required');
      return;
    }
    if (!email || !email.includes('@') || !email.includes('.')) {
      showToast('error', 'Validation Error', 'Valid email is required');
      return;
    }

    const username = email.split('@')[0].toLowerCase().replace(/[^a-z0-9]/g, '');

    setTeacher({
      ...teacher,
      name,
      email,
      username,
      assignedClasses
    });

    modal.remove();
    showToast('success', 'Success', 'Teacher updated successfully');
    Router.navigate('#admin');
  });
};

// ==========================
// RESET PASSWORD MODAL
// ==========================
window.resetTeacherPassword = function(teacherId) {
  const teacher = appState.teachers.find(t => t.id === teacherId);
  if (!teacher) return;

  const modalId = 'resetPasswordModal';
  const existing = document.getElementById(modalId);
  if (existing) existing.remove();

  const modal = document.createElement('div');
  modal.id = modalId;
  modal.className = 'modal-overlay';
  modal.innerHTML = `
    <div class="modal-container modal-sm">
      <div class="modal-header">
        <h3>Reset Password</h3>
        <button class="modal-close" onclick="document.getElementById('${modalId}').remove()">×</button>
      </div>
      <div class="modal-body">
        <p>Reset password for <strong>${teacher.name}</strong></p>
        <div class="form-group" style="margin-top: 1rem;">
          <label for="newPassword">New Temporary Password</label>
          <div style="display: flex; gap: 0.5rem;">
            <input type="text" id="newPassword" placeholder="Enter or generate" />
            <button type="button" class="btn-secondary" id="generatePasswordBtn2">Generate</button>
          </div>
        </div>
      </div>
      <div class="modal-footer">
        <button class="btn-secondary" onclick="document.getElementById('${modalId}').remove()">Cancel</button>
        <button class="btn-primary" id="resetPasswordBtn">Reset Password</button>
      </div>
    </div>
  `;
  document.body.appendChild(modal);

  modal.querySelector('#generatePasswordBtn2').addEventListener('click', () => {
    const password = generateRandomPassword();
    modal.querySelector('#newPassword').value = password;
  });

  modal.querySelector('#resetPasswordBtn').addEventListener('click', () => {
    const newPassword = modal.querySelector('#newPassword').value.trim();
    if (!newPassword) {
      showToast('error', 'Validation Error', 'Please enter a new password');
      return;
    }
    if (newPassword.length < 6) {
      showToast('error', 'Validation Error', 'Password must be at least 6 characters');
      return;
    }

    AuthService.updateTeacherPassword(teacherId, newPassword);
    modal.remove();
    showToast('success', 'Success', `Password reset for ${teacher.name}. Temporary password: ${newPassword}`);
  });
};

// ==========================
// ADD CLASS MODAL
// ==========================
function showAddClassModal(container) {
  const modalId = 'addClassModal';
  const existing = document.getElementById(modalId);
  if (existing) existing.remove();

  const modal = document.createElement('div');
  modal.id = modalId;
  modal.className = 'modal-overlay';
  modal.innerHTML = `
    <div class="modal-container modal-sm">
      <div class="modal-header">
        <h3>Add New Class</h3>
        <button class="modal-close" onclick="document.getElementById('${modalId}').remove()">×</button>
      </div>
      <form id="addClassForm" class="modal-body">
        <div class="form-group">
          <label for="className">Class Name *</label>
          <input type="text" id="className" required placeholder="e.g., Class 8, Grade 10A" />
        </div>
        <div class="form-group">
          <label for="classPassword">Class Password *</label>
          <input type="text" id="classPassword" required placeholder="Password for class login" />
          <small style="color: var(--text-secondary);">This password is used by the class to sign in</small>
        </div>
      </form>
      <div class="modal-footer">
        <button class="btn-secondary" onclick="document.getElementById('${modalId}').remove()">Cancel</button>
        <button class="btn-primary" id="saveClassBtn">Create Class</button>
      </div>
    </div>
  `;
  document.body.appendChild(modal);

  modal.querySelector('#saveClassBtn').addEventListener('click', () => {
    const form = modal.querySelector('#addClassForm');
    const name = form.querySelector('#className').value.trim();
    const password = form.querySelector('#classPassword').value.trim();

    // Validation
    if (!name) {
      showToast('error', 'Validation Error', 'Class name is required');
      form.querySelector('#className').focus();
      return;
    }
    if (!password) {
      showToast('error', 'Validation Error', 'Class password is required');
      form.querySelector('#classPassword').focus();
      return;
    }
    if (password.length < 4) {
      showToast('error', 'Validation Error', 'Password must be at least 4 characters');
      form.querySelector('#classPassword').focus();
      return;
    }

    // Check for duplicate class name
    const existingClass = appState.classes.find(c => c.name.toLowerCase() === name.toLowerCase());
    if (existingClass) {
      showToast('error', 'Validation Error', 'A class with this name already exists');
      form.querySelector('#className').focus();
      return;
    }

    const classId = `class-${Date.now()}`;

    setClass({
      id: classId,
      name,
      password,
      createdAt: new Date().toISOString()
    });

    modal.remove();
    showToast('success', 'Success', `Class ${name} created! Add students now.`);

    // Navigate to the new class page to add students
    window.location.hash = `#admin-class/${classId}`;
    Router.navigate(`#admin-class/${classId}`);
  });
}

// ==========================
// CONFIRMATION MODAL
// ==========================
function showConfirmModal(title, message, onConfirm, confirmText = 'Delete', confirmClass = 'btn-danger') {
  const modalId = 'confirmModal';
  const existing = document.getElementById(modalId);
  if (existing) existing.remove();

  const modal = document.createElement('div');
  modal.id = modalId;
  modal.className = 'modal-overlay';
  modal.innerHTML = `
    <div class="modal-container modal-sm">
      <div class="modal-header">
        <h3>${title}</h3>
        <button class="modal-close" onclick="document.getElementById('${modalId}').remove()">×</button>
      </div>
      <div class="modal-body">
        <p style="color: var(--text-secondary); line-height: 1.5;">${message}</p>
      </div>
      <div class="modal-footer">
        <button class="btn-secondary" id="cancelConfirmBtn">Cancel</button>
        <button class="${confirmClass}" id="confirmActionBtn">${confirmText}</button>
      </div>
    </div>
  `;
  document.body.appendChild(modal);

  modal.querySelector('#cancelConfirmBtn').addEventListener('click', () => {
    modal.remove();
  });

  modal.querySelector('#confirmActionBtn').addEventListener('click', () => {
    modal.remove();
    onConfirm();
  });

  // Close on overlay click
  modal.addEventListener('click', (e) => {
    if (e.target === modal) modal.remove();
  });
}

function deleteTeacherConfirm(teacherId) {
  const teacher = appState.teachers.find(t => t.id === teacherId);
  if (!teacher) return;

  showConfirmModal(
    'Delete Teacher',
    `Are you sure you want to delete <strong>${teacher.name}</strong>?<br><br>This action cannot be undone.`,
    () => {
      deleteTeacher(teacherId);
      showToast('success', 'Success', 'Teacher deleted');
      Router.navigate('#admin');
    }
  );
}

function deleteClassConfirm(classId) {
  const cls = appState.classes.find(c => c.id === classId);
  if (!cls) return;

  showConfirmModal(
    'Delete Class',
    `Are you sure you want to delete <strong>${cls.name}</strong>?<br><br>This will also delete all sessions associated with this class. This action cannot be undone.`,
    () => {
      deleteClass(classId);
      showToast('success', 'Success', 'Class and all sessions deleted');
      Router.navigate('#admin');
    }
  );
}

async function deleteSessionConfirm(sessionId) {
  const session = appState.sessions.find(s => s.id === sessionId);
  if (!session) return;

  showConfirmModal(
    'Delete Session',
    `Are you sure you want to delete session <strong>${session.title}</strong>?<br><br>This action cannot be undone.`,
    async () => {
      try {
        await DataService.deleteSessionFromBackend(sessionId);
        showToast('success', 'Success', 'Session deleted');
        // Refresh current view
        if (Router.currentRoute === 'admin-sessions') {
          const container = document.getElementById('mainContent');
          if (container) {
            renderAdminSessionsView(container, { id: session.classId });
          }
        } else {
          Router.navigate('#admin');
        }
      } catch (e) {
        console.error('Delete session error:', e);
        showToast('error', 'Error', 'Failed to delete session from server');
      }
    }
  );
}

// ==========================
// HELPER: GENERATE PASSWORD
// ==========================
function generateRandomPassword() {
  const chars = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
  let password = '';
  for (let i = 0; i < 10; i++) {
    password += chars.charAt(Math.floor(Math.random() * chars.length));
  }
  return password;
}

// ===================================
// ADMIN CLASS VIEW (STUDENT MANAGEMENT)
// ===================================
function renderAdminClassView(container, params) {
  const classId = params.id;
  const cls = appState.classes.find(c => c.id === classId);

  if (!cls) {
    container.innerHTML = `
      <div class="admin-container">
        <div class="empty-state">
          <h3>Class Not Found</h3>
          <p>The requested class does not exist.</p>
          <button class="btn-primary" onclick="window.location.hash='#admin'">Back to Admin</button>
        </div>
      </div>
    `;
    return;
  }

  const students = getClassStudents(classId);

  container.innerHTML = `
    <div class="admin-container">
      <div class="class-management-header">
        <div class="back-nav">
          <button class="btn-secondary btn-back" onclick="window.location.hash='#admin'">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M15 18l-6-6 6-6"/>
            </svg>
            Back to Admin
          </button>
        </div>
        <div class="class-title-row">
          <h1>${cls.name}</h1>
          <div class="class-header-actions">
            <button class="btn-primary" onclick="window.navigateToClassSessions('${classId}')">View Sessions</button>
            <button class="btn-secondary" onclick="showEditClassModal('${classId}')">Edit Class</button>
            <button class="btn-danger" onclick="deleteClassFromStudentPage('${classId}')">Delete Class</button>
          </div>
        </div>
        <p class="class-password-display">Class Password: <code>${cls.password}</code></p>
      </div>

      <div class="section-actions" style="margin-top: 2rem;">
        <h2>Students (${students.length})</h2>
        <button class="btn-primary" id="addStudentBtn">+ Add Student</button>
      </div>

      <div id="studentsContent" class="students-content">
        <!-- Populated by JavaScript -->
      </div>
    </div>
  `;

  // Populate students
  populateStudentsList(container, classId);

  // Add student button handler
  container.querySelector('#addStudentBtn').addEventListener('click', () => {
    showAddStudentModal(container, classId);
  });
}

function populateStudentsList(container, classId) {
  const content = container.querySelector('#studentsContent');
  const students = getClassStudents(classId);

  if (students.length === 0) {
    content.innerHTML = `
      <div class="empty-state">
        <p>No students in this class yet.</p>
        <p style="color: var(--text-secondary); margin-top: 0.5rem;">Click "Add Student" to add students to this class.</p>
      </div>
    `;
    return;
  }

  // Sort by roll number for display
  const sortedStudents = [...students].sort((a, b) => (a.rollNo || 0) - (b.rollNo || 0));

  let html = '<div class="students-grid">';
  sortedStudents.forEach(student => {
    const photoCount = (student.photos || []).length;
    const primaryPhoto = student.photos && student.photos.length > 0 ? student.photos[0] : null;

    html += `
      <div class="student-card">
        <div class="student-roll-badge">${student.rollNo || '-'}</div>
        <div class="student-photo">
          ${primaryPhoto
            ? `<img src="${primaryPhoto}" alt="${student.name}" />`
            : `<div class="no-photo">
                <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                  <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
                  <circle cx="12" cy="7" r="4"/>
                </svg>
              </div>`
          }
        </div>
        <div class="student-info">
          <h4>${student.name}</h4>
          <p class="photo-count">${photoCount} photo${photoCount !== 1 ? 's' : ''}</p>
        </div>
        <div class="student-actions">
          <button class="btn-sm btn-secondary" onclick="showEditStudentModal('${student.id}')">Edit</button>
          <button class="btn-sm btn-danger" onclick="deleteStudentConfirm('${student.id}', '${classId}')">Delete</button>
        </div>
      </div>
    `;
  });
  html += '</div>';

  content.innerHTML = html;

  // Update the student count in the header
  const countHeader = container.querySelector('.section-actions h2');
  if (countHeader) {
    countHeader.textContent = `Students (${students.length})`;
  }
}

// ==========================
// ADD STUDENT MODAL
// ==========================
function showAddStudentModal(container, classId) {
  const modalId = 'addStudentModal';
  const existing = document.getElementById(modalId);
  if (existing) existing.remove();

  const modal = document.createElement('div');
  modal.id = modalId;
  modal.className = 'modal-overlay';
  modal.innerHTML = `
    <div class="modal-container">
      <div class="modal-header">
        <h3>Add New Student</h3>
        <button class="modal-close" onclick="document.getElementById('${modalId}').remove()">×</button>
      </div>
      <form id="addStudentForm" class="modal-body">
        <div class="form-group">
          <label for="studentName">Student Name *</label>
          <input type="text" id="studentName" required placeholder="e.g., John Doe" />
        </div>
        <div class="form-group">
          <label for="studentPhotos">Photos (for facial recognition)</label>
          <input type="file" id="studentPhotos" accept="image/*" multiple />
          <small style="color: var(--text-secondary);">Upload multiple photos for better recognition accuracy</small>
        </div>
        <div id="photoPreviewContainer" class="photo-preview-container"></div>
      </form>
      <div class="modal-footer">
        <button class="btn-secondary" onclick="document.getElementById('${modalId}').remove()">Cancel</button>
        <button class="btn-primary" id="saveStudentBtn">Add Student</button>
      </div>
    </div>
  `;
  document.body.appendChild(modal);

  // Photo preview handling
  const photoInput = modal.querySelector('#studentPhotos');
  const previewContainer = modal.querySelector('#photoPreviewContainer');
  let selectedPhotos = [];

  photoInput.addEventListener('change', (e) => {
    const files = Array.from(e.target.files);
    previewContainer.innerHTML = '';
    selectedPhotos = [];

    files.forEach((file, index) => {
      const reader = new FileReader();
      reader.onload = (event) => {
        selectedPhotos.push(event.target.result);

        const preview = document.createElement('div');
        preview.className = 'photo-preview';
        preview.innerHTML = `
          <img src="${event.target.result}" alt="Preview ${index + 1}" />
          <button type="button" class="photo-remove" data-index="${index}">×</button>
        `;
        previewContainer.appendChild(preview);

        // Remove photo handler
        preview.querySelector('.photo-remove').addEventListener('click', () => {
          selectedPhotos.splice(index, 1);
          preview.remove();
        });
      };
      reader.readAsDataURL(file);
    });
  });

  modal.querySelector('#saveStudentBtn').addEventListener('click', () => {
    const form = modal.querySelector('#addStudentForm');
    const name = form.querySelector('#studentName').value.trim();

    // Validation
    if (!name) {
      showToast('error', 'Validation Error', 'Student name is required');
      form.querySelector('#studentName').focus();
      return;
    }

    const studentId = `student-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;

    setStudent({
      id: studentId,
      name,
      classId,
      photos: selectedPhotos,
      createdAt: new Date().toISOString()
    });

    modal.remove();
    showToast('success', 'Success', `Student ${name} added successfully`);
    populateStudentsList(container, classId);
  });
}

// ==========================
// EDIT STUDENT MODAL
// ==========================
window.showEditStudentModal = function(studentId) {
  const student = appState.students.find(s => s.id === studentId);
  if (!student) return;

  const modalId = 'editStudentModal';
  const existing = document.getElementById(modalId);
  if (existing) existing.remove();

  const modal = document.createElement('div');
  modal.id = modalId;
  modal.className = 'modal-overlay';

  let existingPhotosHtml = '';
  if (student.photos && student.photos.length > 0) {
    existingPhotosHtml = student.photos.map((photo, idx) => `
      <div class="photo-preview" data-photo-index="${idx}">
        <img src="${photo}" alt="Photo ${idx + 1}" />
        <button type="button" class="photo-remove existing-photo-remove" data-index="${idx}">×</button>
      </div>
    `).join('');
  }

  modal.innerHTML = `
    <div class="modal-container">
      <div class="modal-header">
        <h3>Edit Student</h3>
        <button class="modal-close" onclick="document.getElementById('${modalId}').remove()">×</button>
      </div>
      <form id="editStudentForm" class="modal-body">
        <div class="form-group">
          <label for="editStudentName">Student Name *</label>
          <input type="text" id="editStudentName" required value="${student.name}" />
        </div>
        <div class="form-group">
          <label>Current Photos</label>
          <div id="existingPhotosContainer" class="photo-preview-container">
            ${existingPhotosHtml || '<p style="color: var(--text-secondary);">No photos uploaded</p>'}
          </div>
        </div>
        <div class="form-group">
          <label for="newStudentPhotos">Add More Photos</label>
          <input type="file" id="newStudentPhotos" accept="image/*" multiple />
        </div>
        <div id="newPhotoPreviewContainer" class="photo-preview-container"></div>
      </form>
      <div class="modal-footer">
        <button class="btn-secondary" onclick="document.getElementById('${modalId}').remove()">Cancel</button>
        <button class="btn-primary" id="updateStudentBtn">Save Changes</button>
      </div>
    </div>
  `;
  document.body.appendChild(modal);

  // Track photos to keep and new photos to add
  let photosToKeep = [...(student.photos || [])];
  let newPhotos = [];

  // Handle removing existing photos
  modal.querySelectorAll('.existing-photo-remove').forEach(btn => {
    btn.addEventListener('click', (e) => {
      const index = parseInt(e.target.dataset.index);
      photosToKeep[index] = null; // Mark for removal
      e.target.closest('.photo-preview').remove();
    });
  });

  // Handle new photo uploads
  const newPhotoInput = modal.querySelector('#newStudentPhotos');
  const newPreviewContainer = modal.querySelector('#newPhotoPreviewContainer');

  newPhotoInput.addEventListener('change', (e) => {
    const files = Array.from(e.target.files);
    newPreviewContainer.innerHTML = '';
    newPhotos = [];

    files.forEach((file, index) => {
      const reader = new FileReader();
      reader.onload = (event) => {
        newPhotos.push(event.target.result);

        const preview = document.createElement('div');
        preview.className = 'photo-preview';
        preview.innerHTML = `
          <img src="${event.target.result}" alt="New Photo ${index + 1}" />
          <button type="button" class="photo-remove" data-index="${index}">×</button>
        `;
        newPreviewContainer.appendChild(preview);

        preview.querySelector('.photo-remove').addEventListener('click', () => {
          newPhotos.splice(index, 1);
          preview.remove();
        });
      };
      reader.readAsDataURL(file);
    });
  });

  modal.querySelector('#updateStudentBtn').addEventListener('click', () => {
    const form = modal.querySelector('#editStudentForm');
    const name = form.querySelector('#editStudentName').value.trim();

    if (!name) {
      showToast('error', 'Validation Error', 'Student name is required');
      return;
    }

    // Combine remaining photos with new photos
    const finalPhotos = [...photosToKeep.filter(p => p !== null), ...newPhotos];

    setStudent({
      ...student,
      name,
      photos: finalPhotos
    });

    modal.remove();
    showToast('success', 'Success', 'Student updated successfully');

    // Refresh the page
    const container = document.getElementById('mainContent');
    if (container) {
      renderAdminClassView(container, { id: student.classId });
    }
  });
};

// ==========================
// DELETE STUDENT
// ==========================
window.deleteStudentConfirm = function(studentId, classId) {
  const student = appState.students.find(s => s.id === studentId);
  if (!student) return;

  showConfirmModal(
    'Delete Student',
    `Are you sure you want to delete <strong>${student.name}</strong>?<br><br>This action cannot be undone.`,
    () => {
      deleteStudent(studentId);
      showToast('success', 'Success', 'Student deleted');

      // Check if class should be deleted (0 students remaining)
      const remainingStudents = getClassStudents(classId);
      if (remainingStudents.length === 0) {
        showConfirmModal(
          'Delete Empty Class?',
          'This class now has no students. Would you like to delete the class as well?',
          () => {
            deleteClass(classId);
            showToast('success', 'Success', 'Empty class deleted');
            window.location.hash = '#admin';
            Router.navigate('#admin');
          },
          'Delete Class',
          'btn-danger'
        );
      } else {
        // Refresh the student list
        const container = document.getElementById('mainContent');
        if (container) {
          renderAdminClassView(container, { id: classId });
        }
      }
    }
  );
};

// ==========================
// EDIT CLASS FROM STUDENT PAGE
// ==========================
window.showEditClassModal = function(classId) {
  const cls = appState.classes.find(c => c.id === classId);
  if (!cls) return;

  const modalId = 'editClassModal';
  const existing = document.getElementById(modalId);
  if (existing) existing.remove();

  const modal = document.createElement('div');
  modal.id = modalId;
  modal.className = 'modal-overlay';
  modal.innerHTML = `
    <div class="modal-container modal-sm">
      <div class="modal-header">
        <h3>Edit Class</h3>
        <button class="modal-close" onclick="document.getElementById('${modalId}').remove()">×</button>
      </div>
      <form id="editClassForm" class="modal-body">
        <div class="form-group">
          <label for="editClassName">Class Name *</label>
          <input type="text" id="editClassName" required value="${cls.name}" />
        </div>
        <div class="form-group">
          <label for="editClassPassword">Class Password *</label>
          <input type="text" id="editClassPassword" required value="${cls.password || ''}" />
        </div>
      </form>
      <div class="modal-footer">
        <button class="btn-secondary" onclick="document.getElementById('${modalId}').remove()">Cancel</button>
        <button class="btn-primary" id="updateClassBtn">Save Changes</button>
      </div>
    </div>
  `;
  document.body.appendChild(modal);

  modal.querySelector('#updateClassBtn').addEventListener('click', () => {
    const form = modal.querySelector('#editClassForm');
    const name = form.querySelector('#editClassName').value.trim();
    const password = form.querySelector('#editClassPassword').value.trim();

    if (!name) {
      showToast('error', 'Validation Error', 'Class name is required');
      return;
    }
    if (!password) {
      showToast('error', 'Validation Error', 'Class password is required');
      return;
    }

    setClass({
      ...cls,
      name,
      password
    });

    modal.remove();
    showToast('success', 'Success', 'Class updated successfully');

    // Refresh the page
    const container = document.getElementById('mainContent');
    if (container) {
      renderAdminClassView(container, { id: classId });
    }
  });
};

// ==========================
// DELETE CLASS FROM STUDENT PAGE
// ==========================
window.deleteClassFromStudentPage = function(classId) {
  const cls = appState.classes.find(c => c.id === classId);
  if (!cls) return;

  const studentCount = getClassStudents(classId).length;

  showConfirmModal(
    'Delete Class',
    `Are you sure you want to delete <strong>${cls.name}</strong>?<br><br>${studentCount > 0 ? `This will also delete ${studentCount} student(s).` : ''} This action cannot be undone.`,
    () => {
      // Delete all students in the class
      appState.students = appState.students.filter(s => s.classId !== classId);
      storageService.saveStudents(appState.students);

      // Delete the class
      deleteClass(classId);
      showToast('success', 'Success', 'Class and all students deleted');
      window.location.hash = '#admin';
      Router.navigate('#admin');
    }
  );
};

// ==========================
// ADMIN SESSIONS VIEW (for a specific class)
// ==========================
function renderAdminSessionsView(container, params) {
  const classId = params.id;
  const cls = appState.classes.find(c => c.id === classId);

  if (!cls) {
    container.innerHTML = `
      <div class="empty-state">
        <h3>Class Not Found</h3>
        <p>The class you're looking for doesn't exist.</p>
        <button class="btn-secondary" onclick="Router.navigate('#admin')">Back to Admin</button>
      </div>
    `;
    return;
  }

  const classSessions = appState.sessions.filter(s => s.classId === classId);
  const upcoming = classSessions.filter(s => s.status === 'upcoming' || s.status === 'preparing');
  const live = classSessions.filter(s => s.status === 'live');
  const completed = classSessions.filter(s => s.status === 'completed');

  container.innerHTML = `
    <div class="admin-sessions-page">
      <div class="page-header" style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 2rem;">
        <div>
          <button class="btn-secondary" onclick="Router.navigate('#admin')">← Back to Admin</button>
          <h1 style="margin: 1rem 0 0 0;">${cls.name} - Sessions</h1>
          <p style="color: var(--text-secondary);">Manage sessions for this class</p>
        </div>
        <div style="display: flex; gap: 1rem;">
          <button class="btn-danger" onclick="window.clearCompletedSessionsAdmin('${classId}')" ${completed.length === 0 ? 'disabled' : ''}>
            Clear Completed (${completed.length})
          </button>
        </div>
      </div>

      <!-- Live Sessions -->
      <div class="sessions-section" style="margin-bottom: 2rem;">
        <h2 style="color: #ef4444;">🔴 Live Sessions (${live.length})</h2>
        <div id="liveSessions" class="sessions-list"></div>
      </div>

      <!-- Upcoming Sessions -->
      <div class="sessions-section" style="margin-bottom: 2rem;">
        <h2 style="color: #f59e0b;">⏰ Upcoming Sessions (${upcoming.length})</h2>
        <div id="upcomingSessions" class="sessions-list"></div>
      </div>

      <!-- Completed Sessions -->
      <div class="sessions-section" style="margin-bottom: 2rem;">
        <h2 style="color: #10b981;">✓ Completed Sessions (${completed.length})</h2>
        <div id="completedSessions" class="sessions-list"></div>
      </div>
    </div>
  `;

  // Render session lists
  renderAdminSessionsList(container, '#liveSessions', live, 'live');
  renderAdminSessionsList(container, '#upcomingSessions', upcoming, 'upcoming');
  renderAdminSessionsList(container, '#completedSessions', completed, 'completed');
}

function renderAdminSessionsList(container, selector, sessions, type) {
  const el = container.querySelector(selector);

  if (sessions.length === 0) {
    el.innerHTML = `<p style="color: var(--text-secondary); padding: 1rem;">No ${type} sessions</p>`;
    return;
  }

  let html = '';
  sessions.forEach(session => {
    const statusBadge = {
      'live': '<span class="badge badge-live">🔴 Live</span>',
      'preparing': '<span class="badge badge-upcoming">⏳ Preparing</span>',
      'upcoming': '<span class="badge badge-upcoming">⏰ Upcoming</span>',
      'completed': '<span class="badge badge-completed">✓ Completed</span>'
    }[session.status] || `<span class="badge">${session.status}</span>`;

    html += `
      <div class="session-item" style="background: var(--bg-card); padding: 1rem; border-radius: var(--radius-md); margin-bottom: 0.5rem; border: 1px solid var(--border-color);">
        <div style="display: flex; justify-content: space-between; align-items: flex-start;">
          <div>
            <h4 style="margin: 0 0 0.5rem 0;">${session.title}</h4>
            <p style="color: var(--text-secondary); font-size: 0.875rem; margin: 0;">
              📅 ${session.scheduledDate} • 🕐 ${session.scheduledTime} • ⏱️ ${session.durationMinutes || 45}min
            </p>
            <p style="color: var(--text-secondary); font-size: 0.875rem; margin: 0.25rem 0 0 0;">
              Teacher: ${session.teacherName || 'Unknown'}
            </p>
          </div>
          <div style="display: flex; gap: 0.5rem; align-items: center;">
            ${statusBadge}
            ${(session.status === 'upcoming' || session.status === 'preparing') ? `
              <button class="btn-sm btn-danger" onclick="window.cancelSessionAdmin('${session.id}')">Cancel</button>
            ` : ''}
            ${session.status === 'live' ? `
              <button class="btn-sm btn-primary" onclick="Router.navigate('#live/${session.id}')">Enter</button>
            ` : ''}
            ${session.status === 'completed' ? `
              <button class="btn-sm btn-danger" onclick="window.deleteSessionAdmin('${session.id}')">Delete</button>
            ` : ''}
          </div>
        </div>
      </div>
    `;
  });

  el.innerHTML = html;
}

// Cancel session (admin)
window.cancelSessionAdmin = async function(sessionId) {
  const session = appState.sessions.find(s => s.id === sessionId);
  if (!session) return;

  if (!confirm(`Cancel session "${session.title}"?\n\nThis cannot be undone.`)) return;

  try {
    const response = await fetch(`/api/sessions/${sessionId}/cancel`, {
      method: 'POST'
    });

    if (response.ok) {
      // Update local state
      session.status = 'cancelled';
      appState.sessions = appState.sessions.filter(s => s.id !== sessionId);
      storageService.saveSessions(appState.sessions);
      showToast('success', 'Cancelled', `Session "${session.title}" has been cancelled`);

      // Refresh the view
      const container = document.getElementById('mainContent');
      if (container && Router.currentRoute === 'admin-sessions') {
        renderAdminSessionsView(container, { id: session.classId });
      }
    } else {
      const data = await response.json();
      showToast('error', 'Error', data.message || 'Failed to cancel session');
    }
  } catch (e) {
    console.error('Cancel session error:', e);
    showToast('error', 'Error', 'Failed to cancel session');
  }
};

// Delete single session (admin)
window.deleteSessionAdmin = async function(sessionId) {
  const session = appState.sessions.find(s => s.id === sessionId);
  if (!session) return;

  if (!confirm(`Delete session "${session.title}"?\n\nThis cannot be undone.`)) return;

  try {
    await DataService.deleteSessionFromBackend(sessionId);
    showToast('success', 'Deleted', `Session "${session.title}" has been deleted`);

    // Refresh the view
    const container = document.getElementById('mainContent');
    if (container && Router.currentRoute === 'admin-sessions') {
      renderAdminSessionsView(container, { id: session.classId });
    }
  } catch (e) {
    console.error('Delete session error:', e);
    showToast('error', 'Error', 'Failed to delete session from server');
  }
};

// Clear completed sessions (admin)
window.clearCompletedSessionsAdmin = async function(classId) {
  const completed = appState.sessions.filter(s => s.classId === classId && s.status === 'completed');

  if (completed.length === 0) {
    showToast('info', 'No Sessions', 'No completed sessions to clear');
    return;
  }

  if (!confirm(`Clear ${completed.length} completed session(s) for this class?\n\nThis cannot be undone.`)) return;

  console.log('Clearing completed sessions for class:', classId);

  try {
    const response = await fetch('/api/sessions/clear-completed', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ classId, role: 'admin' })
    });

    // Check if response is JSON before parsing
    const contentType = response.headers.get('content-type');
    if (!contentType || !contentType.includes('application/json')) {
      console.error('Server returned non-JSON response:', contentType);
      const text = await response.text();
      console.error('Response body:', text.substring(0, 500));
      throw new Error('Server returned invalid response format (expected JSON, got HTML/text)');
    }

    const data = await response.json();
    console.log('Clear sessions response:', data);

    if (response.ok && data.success) {
      // Update local state
      appState.sessions = appState.sessions.filter(s => !(s.classId === classId && s.status === 'completed'));
      storageService.saveSessions(appState.sessions);
      showToast('success', 'Cleared', `${data.deleted_count || completed.length} completed sessions cleared`);

      // Refresh the view
      const container = document.getElementById('mainContent');
      if (container && Router.currentRoute === 'admin-sessions') {
        renderAdminSessionsView(container, { id: classId });
      }
    } else {
      const errorMsg = data.message || 'Failed to clear sessions';
      console.error('Clear sessions failed:', errorMsg);
      showToast('error', 'Error', errorMsg);
    }
  } catch (e) {
    console.error('Clear sessions error:', e);
    showToast('error', 'Network Error', `Could not clear sessions: ${e.message || 'Server unreachable'}`);
  }
};

// Export
if (typeof module !== 'undefined' && module.exports) {
  module.exports = { renderAdminView, renderAdminClassView, renderAdminSessionsView };
}
