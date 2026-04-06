// ===================================
// BACKEND DATA SERVICE
// ===================================

const API_BASE = '/api';  // Relative URL - served from same Flask server (port 5000)

const DataService = {
  /**
   * Initialize - fetch data from backend
   */
  async initialize() {
    console.log('[DataService] Initializing from backend...');
    try {
      await this.fetchSessions();
      console.log('[DataService] Data loaded from backend');
    } catch (e) {
      console.error('[DataService] Backend unavailable, using cached data:', e);
    }
  },

  /**
   * Initialize seed data for admin/teacher (only if empty)
   * This creates local-only class/teacher data for demo purposes
   */
  initializeSeedData() {
    // Initialize classes if empty (local storage only)
    if (appState.classes.length === 0) {
      const classes = [
        {
          id: 'class8',
          name: 'Class 8',
          grade: '8',
          students: 42,
          teacherId: 'teacher1',
          password: 'class8pass',
          description: 'Grade 8 Science and Mathematics',
          createdAt: '2026-01-15'
        },
        {
          id: 'class9',
          name: 'Class 9',
          grade: '9',
          students: 38,
          teacherId: 'teacher1',
          password: 'class9pass',
          description: 'Grade 9 Advanced Science',
          createdAt: '2026-01-15'
        }
      ];
      classes.forEach(c => setClass(c));
    }

    // Initialize teachers if empty (local storage only)
    if (appState.teachers.length === 0) {
      const teachers = [
        {
          id: 'teacher1',
          name: 'Anita Joseph',
          username: 'anita.joseph',
          email: 'anita.joseph@senku.edu',
          password: 'teacher123',
          assignedClasses: ['class8', 'class9'],
          department: 'STEM',
          createdAt: '2026-01-15'
        }
      ];
      teachers.forEach(t => setTeacher(t));
    }

    // Initialize students if empty (local storage only)
    if (!appState.students || appState.students.length === 0) {
      const students = [
        { id: 'student1', name: 'Aarav Patel', classId: 'class8', photos: [], createdAt: '2026-01-15' },
        { id: 'student2', name: 'Diya Sharma', classId: 'class8', photos: [], createdAt: '2026-01-15' },
        { id: 'student3', name: 'Rohan Kumar', classId: 'class8', photos: [], createdAt: '2026-01-15' },
        { id: 'student4', name: 'Ananya Singh', classId: 'class9', photos: [], createdAt: '2026-01-15' },
        { id: 'student5', name: 'Vivaan Gupta', classId: 'class9', photos: [], createdAt: '2026-01-15' }
      ];
      students.forEach(s => setStudent(s));
    }

    // Sessions are NOT seeded - they come from backend only
    console.log('[DataService] Local seed data initialized (sessions from backend)');
  },

  /**
   * Fetch all sessions from backend
   */
  async fetchSessions() {
    try {
      const response = await fetch(`${API_BASE}/sessions`);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const data = await response.json();
      if (data.success && data.sessions) {
        // Map backend session format to frontend format
        appState.sessions = data.sessions.map(s => ({
          id: s.session_id || s.id,
          title: s.title,
          classId: s.classId || s.class,
          className: s.className || s.classId || s.class,
          teacherId: s.teacherId,
          teacherName: s.teacherName,
          scheduledDate: s.scheduledDate,
          scheduledTime: s.scheduledTime,
          durationMinutes: s.durationMinutes || 45,
          pdfHash: s.pdfHash,
          pdfPath: s.pdfPath,
          notes: s.notes,
          status: s.status || 'upcoming',
          createdAt: s.createdAt,
          updatedAt: s.updatedAt
        }));
        // Also save to localStorage for offline access
        storageService.saveSessions(appState.sessions);
        console.log(`[DataService] Loaded ${appState.sessions.length} sessions from backend`);
      }
      return appState.sessions;
    } catch (e) {
      console.error('[DataService] fetchSessions error:', e);
      // Fall back to localStorage
      appState.sessions = storageService.loadSessions();
      return appState.sessions;
    }
  },

  /**
   * Get all classes
   */
  getClasses() {
    return appState.classes;
  },

  /**
   * Get class by ID
   */
  getClass(classId) {
    return appState.classes.find(c => c.id === classId);
  },

  /**
   * Get all teachers
   */
  getTeachers() {
    return appState.teachers;
  },

  /**
   * Get teacher by ID
   */
  getTeacher(teacherId) {
    return appState.teachers.find(t => t.id === teacherId);
  },

  /**
   * Get all sessions
   */
  getSessions() {
    return appState.sessions;
  },

  /**
   * Get session by ID
   */
  getSession(sessionId) {
    return appState.sessions.find(s => s.id === sessionId);
  },

  /**
   * Get sessions for a class
   */
  getClassSessions(classId) {
    return getClassSessions(classId);
  },

  /**
   * Get teacher's sessions
   */
  getTeacherSessions(teacherId) {
    return appState.sessions.filter(s => s.teacherId === teacherId);
  },

  /**
   * Create new session via backend API
   */
  async createSession(sessionData, pdfFile) {
    try {
      const formData = new FormData();
      formData.append('title', sessionData.title);
      formData.append('classId', sessionData.classId);
      formData.append('className', sessionData.className || sessionData.classId);
      formData.append('teacherId', sessionData.teacherId);
      formData.append('teacherName', sessionData.teacherName);
      formData.append('scheduledDate', sessionData.scheduledDate);
      formData.append('scheduledTime', sessionData.scheduledTime);
      formData.append('durationMinutes', sessionData.durationMinutes || 45);
      formData.append('notes', sessionData.notes || '');

      if (pdfFile) {
        formData.append('pdf', pdfFile);
      }

      const response = await fetch(`${API_BASE}/sessions`, {
        method: 'POST',
        body: formData
      });

      // Check content type to ensure we got JSON
      const contentType = response.headers.get('content-type');
      if (!contentType || !contentType.includes('application/json')) {
        const text = await response.text();
        console.error('[DataService] Non-JSON response:', text.substring(0, 500));
        throw new Error('Server returned non-JSON response. Is the Flask server running? (python server.py)');
      }

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.message || `HTTP ${response.status}`);
      }

      const data = await response.json();
      if (data.success && data.session) {
        // Add to local state
        const session = {
          id: data.session.session_id || data.session.id,
          title: data.session.title,
          classId: data.session.classId,
          className: data.session.className,
          teacherId: data.session.teacherId,
          teacherName: data.session.teacherName,
          scheduledDate: data.session.scheduledDate,
          scheduledTime: data.session.scheduledTime,
          durationMinutes: data.session.durationMinutes,
          pdfHash: data.session.pdfHash,
          pdfPath: data.session.pdfPath,
          notes: data.session.notes,
          status: data.session.status || 'upcoming',
          createdAt: data.session.createdAt,
          updatedAt: data.session.updatedAt
        };
        appState.sessions.push(session);
        storageService.saveSessions(appState.sessions);
        console.log('[DataService] Session created:', session.id);
        return session;
      }
      throw new Error(data.message || 'Failed to create session');
    } catch (e) {
      console.error('[DataService] createSession error:', e);
      throw e;
    }
  },

  /**
   * Update session status via backend API
   */
  async updateSessionStatus(sessionId, newStatus) {
    try {
      const response = await fetch(`${API_BASE}/sessions/${sessionId}/status`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: newStatus })
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const data = await response.json();
      if (data.success) {
        // Update local state
        updateSessionStatus(sessionId, newStatus);
        console.log(`[DataService] Session ${sessionId} status updated to ${newStatus}`);
        return data.session;
      }
      throw new Error(data.message || 'Failed to update status');
    } catch (e) {
      console.error('[DataService] updateSessionStatus error:', e);
      // Update locally anyway
      updateSessionStatus(sessionId, newStatus);
      throw e;
    }
  },

  /**
   * Delete session via backend API
   */
  async deleteSessionFromBackend(sessionId) {
    try {
      const response = await fetch(`${API_BASE}/sessions/${sessionId}`, {
        method: 'DELETE'
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      // Remove from local state
      deleteSession(sessionId);
      console.log('[DataService] Session deleted:', sessionId);
      return true;
    } catch (e) {
      console.error('[DataService] deleteSession error:', e);
      // Delete locally anyway
      deleteSession(sessionId);
      throw e;
    }
  },

  /**
   * Get all students
   */
  getStudents() {
    return appState.students || [];
  },

  /**
   * Get students for a class
   */
  getStudentsForClass(classId) {
    return getClassStudents(classId);
  },

  /**
   * Sync sessions from backend (call periodically)
   */
  async syncSessions() {
    try {
      await this.fetchSessions();
    } catch (e) {
      console.error('[DataService] syncSessions error:', e);
    }
  },

  /**
   * Reset all data
   */
  resetData() {
    appState.classes = [];
    appState.teachers = [];
    appState.sessions = [];
    appState.students = [];
    storageService.clearAll();
    this.initializeSeedData();
  }
};

// Export
if (typeof module !== 'undefined' && module.exports) {
  module.exports = DataService;
}
