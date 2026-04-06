// ===================================
// CENTRAL STATE MANAGEMENT
// ===================================

/**
 * appState - Single source of truth for all application state
 * Structured for role-based access control and multi-user support
 */
const appState = {
  // --- Authentication & User ---
  isLoggedIn: false,
  role: null,                    // "admin" | "teacher" | "class"
  user: {
    id: null,
    username: null,
    displayName: null,
    role: null,
    assignedClasses: [],         // For teachers: which classes they manage
    classId: null                // For class users: their single class ID
  },

  // --- Platform Data (shared) ---
  classes: [],                   // All classes in platform
  teachers: [],                  // All teachers in platform
  sessions: [],                  // All sessions in platform
  students: [],                  // All students in platform

  // --- Teaching/PDF State (from original app) ---
  pdfProcessed: false,
  pdfHash: null,
  curriculum: null,
  teachingActive: false,
  teachingPaused: false,
  voiceEnabled: true,
  currentFile: null,
  teachingReader: null,
  audioController: null,

  // --- UI State ---
  selectedClassId: null,         // Current class workspace (for teacher)
  currentSession: null,          // Currently active session ({id, title, status, ...})
  selectedTab: "dashboard",      // Current view/section
  backendOnline: false           // Backend health status
};

/**
 * STATE GETTERS - Role-aware filtering
 */

/**
 * Get sessions visible to current user based on role
 */
function getVisibleSessions() {
  if (!appState.isLoggedIn) return [];

  if (appState.role === "admin") {
    // Admin sees all sessions
    return appState.sessions;
  } else if (appState.role === "teacher") {
    // Teacher sees sessions for their assigned classes
    return appState.sessions.filter(s =>
      appState.user.assignedClasses.includes(s.classId)
    );
  } else if (appState.role === "class") {
    // Class user sees only their own class sessions
    return appState.sessions.filter(s =>
      s.classId === appState.user.classId
    );
  }

  return [];
}

/**
 * Get classes visible to current user based on role
 */
function getVisibleClasses() {
  if (!appState.isLoggedIn) return [];

  if (appState.role === "admin") {
    // Admin sees all classes
    return appState.classes;
  } else if (appState.role === "teacher") {
    // Teacher sees only their assigned classes
    return appState.classes.filter(c =>
      appState.user.assignedClasses.includes(c.id)
    );
  } else if (appState.role === "class") {
    // Class user can see their own class
    return appState.classes.filter(c =>
      c.id === appState.user.classId
    );
  }

  return [];
}

/**
 * Get sessions filtered by status
 */
function getSessionsByStatus(status) {
  return getVisibleSessions().filter(s => s.status === status);
}

/**
 * Get sessions for a specific class
 */
function getClassSessions(classId) {
  return appState.sessions.filter(s => s.classId === classId);
}

/**
 * Get live sessions (across all visible)
 */
function getLiveSessions() {
  return getVisibleSessions().filter(s => s.status === "live");
}

/**
 * Get upcoming sessions (across all visible)
 */
function getUpcomingSessions() {
  return getVisibleSessions().filter(s => s.status === "upcoming");
}

/**
 * Get completed sessions (across all visible)
 */
function getCompletedSessions() {
  return getVisibleSessions().filter(s => s.status === "completed");
}

/**
 * STATE SETTERS - Update methods with persistence
 */

/**
 * Login user
 */
function setUser(username, role, displayName, assignedClasses = [], classId = null) {
  appState.isLoggedIn = true;
  appState.role = role;
  appState.user = {
    id: username,
    username,
    displayName,
    role,
    assignedClasses,
    classId
  };

  // Persist to storage
  storageService.saveUser(appState.user, appState.isLoggedIn);
}

/**
 * Logout user
 */
function logout() {
  appState.isLoggedIn = false;
  appState.role = null;
  appState.user = {
    id: null,
    username: null,
    displayName: null,
    role: null,
    assignedClasses: [],
    classId: null
  };
  appState.selectedClassId = null;
  appState.currentSession = null;

  // Clear storage
  storageService.clearUser();
}

/**
 * Update session status (calls backend API)
 */
async function updateSessionStatus(sessionId, newStatus) {
  try {
    // Determine which endpoint to use based on status
    let endpoint;
    let method = 'PUT';

    if (newStatus === 'completed') {
      // Use dedicated end endpoint for completing sessions
      endpoint = `/api/sessions/${sessionId}/end`;
      method = 'POST';
    } else if (newStatus === 'cancelled') {
      // Use dedicated cancel endpoint
      endpoint = `/api/sessions/${sessionId}/cancel`;
      method = 'POST';
    } else {
      // Use generic status update endpoint
      endpoint = `/api/sessions/${sessionId}/status`;
      method = 'PUT';
    }

    // Call backend API
    const response = await fetch(endpoint, {
      method: method,
      headers: { 'Content-Type': 'application/json' },
      body: method === 'PUT' ? JSON.stringify({ status: newStatus }) : undefined
    });

    if (!response.ok) {
      throw new Error(`Failed to update session status: ${response.statusText}`);
    }

    const data = await response.json();

    if (data.success && data.session) {
      // Update local state with backend response
      const session = appState.sessions.find(s => s.id === sessionId);
      if (session) {
        Object.assign(session, data.session);
        storageService.saveSessions(appState.sessions);
      }
      return data.session;
    }

    throw new Error(data.message || 'Failed to update session');
  } catch (error) {
    console.error('[updateSessionStatus] Error:', error);
    // Fallback: update local state only (with guard)
    const session = appState.sessions.find(s => s.id === sessionId);
    if (session) {
      // GUARD: Never resurrect completed/cancelled sessions locally
      const oldStatus = session.status;
      if ((oldStatus === 'completed' || oldStatus === 'cancelled') &&
          (newStatus === 'live' || newStatus === 'preparing' || newStatus === 'upcoming')) {
        console.warn(`[updateSessionStatus] Blocked local resurrection: ${sessionId} ${oldStatus} -> ${newStatus}`);
        return session;  // Return unchanged
      }
      session.status = newStatus;
      session.updatedAt = new Date().toISOString();
      storageService.saveSessions(appState.sessions);
      return session;
    }
    return null;
  }
}

/**
 * Add new session
 */
function addSession(session) {
  if (!session.id) {
    session.id = `session-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
  }
  if (!session.createdAt) {
    session.createdAt = new Date().toISOString();
  }
  if (!session.updatedAt) {
    session.updatedAt = session.createdAt;
  }

  appState.sessions.push(session);
  storageService.saveSessions(appState.sessions);
  return session;
}

/**
 * Update session
 */
function updateSession(sessionId, updates) {
  const idx = appState.sessions.findIndex(s => s.id === sessionId);
  if (idx !== -1) {
    appState.sessions[idx] = {
      ...appState.sessions[idx],
      ...updates,
      updatedAt: new Date().toISOString()
    };
    storageService.saveSessions(appState.sessions);
    return appState.sessions[idx];
  }
  return null;
}

/**
 * Delete session
 */
function deleteSession(sessionId) {
  appState.sessions = appState.sessions.filter(s => s.id !== sessionId);
  storageService.saveSessions(appState.sessions);
}

/**
 * Add or update class
 */
function setClass(classData) {
  const idx = appState.classes.findIndex(c => c.id === classData.id);
  if (idx !== -1) {
    appState.classes[idx] = { ...appState.classes[idx], ...classData };
  } else {
    appState.classes.push(classData);
  }
  storageService.saveClasses(appState.classes);
}

/**
 * Delete class
 */
function deleteClass(classId) {
  appState.classes = appState.classes.filter(c => c.id !== classId);
  // Also delete sessions for this class
  appState.sessions = appState.sessions.filter(s => s.classId !== classId);
  storageService.saveClasses(appState.classes);
  storageService.saveSessions(appState.sessions);
}

/**
 * Add or update teacher
 */
function setTeacher(teacherData) {
  const idx = appState.teachers.findIndex(t => t.id === teacherData.id);
  if (idx !== -1) {
    appState.teachers[idx] = { ...appState.teachers[idx], ...teacherData };
  } else {
    appState.teachers.push(teacherData);
  }
  storageService.saveTeachers(appState.teachers);
}

/**
 * Delete teacher
 */
function deleteTeacher(teacherId) {
  appState.teachers = appState.teachers.filter(t => t.id !== teacherId);
  storageService.saveTeachers(appState.teachers);
}

/**
 * Add or update student
 */
function setStudent(studentData) {
  const idx = appState.students.findIndex(s => s.id === studentData.id);
  if (idx !== -1) {
    appState.students[idx] = { ...appState.students[idx], ...studentData };
  } else {
    appState.students.push(studentData);
  }
  storageService.saveStudents(appState.students);

  // Recalculate roll numbers for the class after any student change
  if (studentData.classId) {
    recalculateRollNumbers(studentData.classId);
  }
}

/**
 * Delete student
 */
function deleteStudent(studentId) {
  // Get the classId before deleting (for roll recalculation)
  const student = appState.students.find(s => s.id === studentId);
  const classId = student?.classId;

  appState.students = appState.students.filter(s => s.id !== studentId);
  storageService.saveStudents(appState.students);

  // Recalculate roll numbers for remaining students in the class
  if (classId) {
    recalculateRollNumbers(classId);
  }
}

/**
 * Get students for a class
 */
function getClassStudents(classId) {
  return appState.students.filter(s => s.classId === classId);
}

/**
 * Recalculate roll numbers for all students in a class
 * Roll numbers are assigned alphabetically by name (case-insensitive)
 */
function recalculateRollNumbers(classId) {
  const classStudents = appState.students
    .filter(s => s.classId === classId)
    .sort((a, b) => a.name.toLowerCase().localeCompare(b.name.toLowerCase()));

  // Assign roll numbers based on alphabetical order
  classStudents.forEach((student, index) => {
    const studentIndex = appState.students.findIndex(s => s.id === student.id);
    if (studentIndex !== -1) {
      appState.students[studentIndex].rollNo = index + 1;
    }
  });

  // Save to storage
  storageService.saveStudents(appState.students);
}

/**
 * Update teaching state (PDF processing)
 */
function setPDFProcessed(hash, curriculum) {
  appState.pdfProcessed = true;
  appState.pdfHash = hash;
  appState.curriculum = curriculum;
}

/**
 * Reset teaching state
 */
function resetTeachingState() {
  appState.pdfProcessed = false;
  appState.pdfHash = null;
  appState.curriculum = null;
  appState.teachingActive = false;
  appState.teachingPaused = false;
  appState.currentFile = null;
  appState.teachingReader = null;
  appState.audioController = null;
}

/**
 * Set teaching as active
 */
function setTeachingActive(session) {
  appState.teachingActive = true;
  appState.teachingPaused = false;
  appState.currentSession = session;
}

/**
 * Set teaching as paused/resumed
 */
function setTeachingPaused(paused) {
  appState.teachingPaused = paused;
}

/**
 * Update backend status
 */
function setBackendOnline(online) {
  appState.backendOnline = online;
}

/**
 * Storage Service - handles localStorage persistence
 */
const storageService = {
  KEYS: {
    USER: 'senku_user',
    IS_LOGGED_IN: 'senku_is_logged_in',
    CLASSES: 'senku_classes',
    TEACHERS: 'senku_teachers',
    SESSIONS: 'senku_sessions',
    STUDENTS: 'senku_students'
  },

  saveUser(user, isLoggedIn) {
    localStorage.setItem(this.KEYS.USER, JSON.stringify(user));
    localStorage.setItem(this.KEYS.IS_LOGGED_IN, JSON.stringify(isLoggedIn));
  },

  loadUser() {
    const user = localStorage.getItem(this.KEYS.USER);
    const isLoggedIn = localStorage.getItem(this.KEYS.IS_LOGGED_IN);
    return {
      user: user ? JSON.parse(user) : null,
      isLoggedIn: isLoggedIn ? JSON.parse(isLoggedIn) : false
    };
  },

  clearUser() {
    localStorage.removeItem(this.KEYS.USER);
    localStorage.removeItem(this.KEYS.IS_LOGGED_IN);
  },

  saveClasses(classes) {
    localStorage.setItem(this.KEYS.CLASSES, JSON.stringify(classes));
  },

  loadClasses() {
    const data = localStorage.getItem(this.KEYS.CLASSES);
    return data ? JSON.parse(data) : [];
  },

  saveTeachers(teachers) {
    localStorage.setItem(this.KEYS.TEACHERS, JSON.stringify(teachers));
  },

  loadTeachers() {
    const data = localStorage.getItem(this.KEYS.TEACHERS);
    return data ? JSON.parse(data) : [];
  },

  saveSessions(sessions) {
    localStorage.setItem(this.KEYS.SESSIONS, JSON.stringify(sessions));
  },

  loadSessions() {
    const data = localStorage.getItem(this.KEYS.SESSIONS);
    return data ? JSON.parse(data) : [];
  },

  saveStudents(students) {
    localStorage.setItem(this.KEYS.STUDENTS, JSON.stringify(students));
  },

  loadStudents() {
    const data = localStorage.getItem(this.KEYS.STUDENTS);
    return data ? JSON.parse(data) : [];
  },

  clearAll() {
    Object.values(this.KEYS).forEach(key => localStorage.removeItem(key));
  }
};

/**
 * Initialize app state from storage
 */
function initializeState() {
  const savedUser = storageService.loadUser();
  if (savedUser.isLoggedIn && savedUser.user) {
    appState.isLoggedIn = true;
    appState.role = savedUser.user.role;
    appState.user = savedUser.user;
  }

  appState.classes = storageService.loadClasses();
  appState.teachers = storageService.loadTeachers();
  appState.sessions = storageService.loadSessions();
  appState.students = storageService.loadStudents();
}

// Export all functions
if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    appState,
    getVisibleSessions,
    getVisibleClasses,
    getSessionsByStatus,
    getClassSessions,
    getLiveSessions,
    getUpcomingSessions,
    getCompletedSessions,
    setUser,
    logout,
    updateSessionStatus,
    addSession,
    updateSession,
    deleteSession,
    setClass,
    deleteClass,
    setTeacher,
    deleteTeacher,
    setStudent,
    deleteStudent,
    getClassStudents,
    recalculateRollNumbers,
    setPDFProcessed,
    resetTeachingState,
    setTeachingActive,
    setTeachingPaused,
    setBackendOnline,
    storageService,
    initializeState
  };
}
