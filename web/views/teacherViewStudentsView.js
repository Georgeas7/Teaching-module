// ===================================
// TEACHER VIEW STUDENTS PAGE
// ===================================

function renderTeacherViewStudentsView(container, params) {
  const classId = params.id;
  const cls = DataService.getClass(classId);
  const students = getClassStudents(classId);

  if (!cls || !appState.user.assignedClasses.includes(classId)) {
    container.innerHTML = `
      <div class="empty-state">
        <h3>Class Not Found</h3>
        <p>You don't have access to this class.</p>
      </div>
    `;
    return;
  }

  container.innerHTML = `
    <div style="background: linear-gradient(135deg, var(--bg-primary) 0%, var(--bg-secondary) 100%); min-height: 100vh; padding: 2rem;">
      <!-- Header -->
      <div style="margin-bottom: 2rem;">
        <button class="btn-secondary" onclick="Router.navigate('#teacher-class/${classId}')" style="margin-bottom: 1rem;">← Back to Class</button>
        <h1 style="color: var(--text-primary); font-size: 2.5rem; margin: 0.5rem 0;">👥 Students in ${cls.name}</h1>
        <p style="color: var(--text-secondary); font-size: 1.1rem;">Total Students: <strong style="color: var(--text-primary);">${students.length}</strong></p>
      </div>

      <!-- Students Table Container -->
      <div style="background: var(--bg-card); border: 1px solid var(--border-color); border-radius: 1rem; padding: 2rem; backdrop-filter: blur(10px); max-width: 900px;">
        ${students.length === 0 ? `
          <div style="text-align: center; padding: 3rem 2rem; color: var(--text-secondary);">
            <p style="font-size: 1.2rem; margin: 0;">📭 No students added to this class yet</p>
            <p style="font-size: 0.95rem; margin-top: 0.5rem;">Contact your administrator to add students.</p>
          </div>
        ` : `
          <div style="overflow-x: auto;">
            <table style="width: 100%; border-collapse: collapse;">
              <thead>
                <tr style="border-bottom: 2px solid var(--border-color);">
                  <th style="padding: 1rem 1.5rem; text-align: left; color: var(--text-primary); font-weight: 700; font-size: 0.95rem;">Roll No.</th>
                  <th style="padding: 1rem 1.5rem; text-align: left; color: var(--text-primary); font-weight: 700; font-size: 0.95rem;">Student Name</th>
                </tr>
              </thead>
              <tbody>
                ${students.map((student, index) => `
                  <tr style="border-bottom: 1px solid var(--border-color); transition: background 0.2s ease;">
                    <td style="padding: 1rem 1.5rem; color: var(--text-secondary);">${student.rollNo || '-'}</td>
                    <td style="padding: 1rem 1.5rem; color: var(--text-primary); font-weight: 500;">${student.name}</td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        `}
      </div>

      <!-- Info Section -->
      <div style="margin-top: 2rem; color: var(--text-secondary); font-size: 0.9rem;">
        <p>📝 This is a read-only view of students in this class. To manage students, contact your administrator.</p>
      </div>
    </div>
  `;
}

// Export
if (typeof module !== 'undefined' && module.exports) {
  module.exports = renderTeacherViewStudentsView;
}
