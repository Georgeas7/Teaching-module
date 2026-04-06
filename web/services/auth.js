// ===================================
// MOCK AUTHENTICATION SERVICE
// ===================================

// Hardcoded admin credentials
const ADMIN_CREDENTIALS = {
  username: 'admin',
  password: 'admin123'
};

const AuthService = {
  /**
   * Attempt to login based on role and identifier
   * @param {string} role - 'admin' | 'teacher' | 'class'
   * @param {string} identifier - username for admin, email for teacher, class name for class
   * @param {string} password
   * @returns {object|null} User object if successful, null if failed
   */
  login(role, identifier, password) {
    if (role === 'admin') {
      return this.loginAdmin(identifier, password);
    } else if (role === 'teacher') {
      return this.loginTeacher(identifier, password);
    } else if (role === 'class') {
      return this.loginClass(identifier, password);
    }
    return null;
  },

  /**
   * Admin login with hardcoded credentials
   */
  loginAdmin(username, password) {
    if (username === ADMIN_CREDENTIALS.username && password === ADMIN_CREDENTIALS.password) {
      console.log('[Auth] Admin login successful');
      return {
        id: 'admin',
        username: 'admin',
        displayName: 'Admin',
        role: 'admin',
        email: 'admin@senku.local'
      };
    }
    console.warn('[Auth] Admin login failed');
    return null;
  },

  /**
   * Teacher login with email
   */
  loginTeacher(email, password) {
    // Find teacher by email in appState.teachers
    const teacher = appState.teachers.find(t => t.email.toLowerCase() === email.toLowerCase());

    if (!teacher) {
      console.warn(`[Auth] Teacher login failed: email '${email}' not found`);
      return null;
    }

    if (teacher.password !== password) {
      console.warn(`[Auth] Teacher login failed: invalid password for '${email}'`);
      return null;
    }

    console.log(`[Auth] Teacher login successful: ${email}`);
    return {
      id: teacher.id,
      username: teacher.username || teacher.email.split('@')[0],
      displayName: teacher.name,
      role: 'teacher',
      email: teacher.email,
      assignedClasses: teacher.assignedClasses || []
    };
  },

  /**
   * Class login with class name
   */
  loginClass(className, password) {
    // Find class by name in appState.classes
    const classData = appState.classes.find(c => c.name.toLowerCase() === className.toLowerCase());

    if (!classData) {
      console.warn(`[Auth] Class login failed: class '${className}' not found`);
      return null;
    }

    if (classData.password !== password) {
      console.warn(`[Auth] Class login failed: invalid password for '${className}'`);
      return null;
    }

    console.log(`[Auth] Class login successful: ${className}`);
    return {
      id: classData.id,
      username: classData.id,
      displayName: classData.name,
      role: 'class',
      classId: classData.id
    };
  },

  /**
   * Check if user is logged in
   */
  isAuthenticated() {
    return appState.isLoggedIn;
  },

  /**
   * Get current user
   */
  getCurrentUser() {
    return appState.isLoggedIn ? appState.user : null;
  },

  /**
   * Get current role
   */
  getCurrentRole() {
    return appState.role;
  },

  /**
   * Logout current user
   */
  logout() {
    console.log(`[Auth] Logout: ${appState.user.displayName}`);
    logout();
  },

  /**
   * Check if current user can access resource
   */
  canAccess(requiredRole) {
    if (!this.isAuthenticated()) return false;
    if (Array.isArray(requiredRole)) {
      return requiredRole.includes(appState.role);
    }
    return appState.role === requiredRole;
  },

  /**
   * Update teacher password
   */
  updateTeacherPassword(teacherId, newPassword) {
    const teacher = appState.teachers.find(t => t.id === teacherId);
    if (teacher) {
      teacher.password = newPassword;
      setTeacher(teacher);
      return true;
    }
    return false;
  },

  /**
   * Admin reset teacher password
   */
  adminResetTeacherPassword(teacherId, newPassword) {
    return this.updateTeacherPassword(teacherId, newPassword);
  }
};

// Export
if (typeof module !== 'undefined' && module.exports) {
  module.exports = AuthService;
}
