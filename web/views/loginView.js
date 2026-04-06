// ===================================
// LOGIN VIEW (ROLE-SPECIFIC SIGN-IN)
// ===================================

/**
 * Render role-specific sign-in form
 * @param {HTMLElement} container
 * @param {Object} params - { role: 'admin' | 'teacher' | 'class' }
 */
function renderLoginView(container, params = {}) {
  const role = params.role || 'admin';

  // Role-specific configuration
  const roleConfig = {
    admin: {
      title: 'Admin Sign In',
      fields: [
        { id: 'username', label: 'Username', type: 'text', placeholder: 'Enter admin username' },
        { id: 'password', label: 'Password', type: 'password', placeholder: 'Enter password' }
      ],
      showForgotPassword: false
    },
    teacher: {
      title: 'Teacher Sign In',
      fields: [
        { id: 'email', label: 'Email', type: 'email', placeholder: 'Enter your email' },
        { id: 'password', label: 'Password', type: 'password', placeholder: 'Enter password' }
      ],
      showForgotPassword: true
    },
    class: {
      title: 'Class Sign In',
      fields: [
        { id: 'classname', label: 'Class Name', type: 'text', placeholder: 'Enter class name (e.g., Class 8)' },
        { id: 'password', label: 'Password', type: 'password', placeholder: 'Enter class password' }
      ],
      showForgotPassword: false
    }
  };

  const config = roleConfig[role];

  container.innerHTML = `
    <div class="auth-layout">
      <div class="login-container">
        <div class="login-box">
          <div class="back-to-role">
            <button class="btn-back" id="backToRoleBtn">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M19 12H5M12 19l-7-7 7-7"/>
              </svg>
              Back to role selection
            </button>
          </div>

          <div class="login-header">
            <svg width="48" height="48" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M16 4L4 10L16 16L28 10L16 4Z" fill="url(#gradient1)" />
              <path d="M4 16L16 22L28 16" stroke="url(#gradient1)" stroke-width="2" stroke-linecap="round" />
              <path d="M4 22L16 28L28 22" stroke="url(#gradient1)" stroke-width="2" stroke-linecap="round" />
              <defs>
                <linearGradient id="gradient1" x1="4" y1="4" x2="28" y2="28">
                  <stop offset="0%" stop-color="#667eea" />
                  <stop offset="100%" stop-color="#764ba2" />
                </linearGradient>
              </defs>
            </svg>
            <h1>${config.title}</h1>
            <p>Sign in to continue to Senku</p>
          </div>

          <form id="loginForm" class="login-form">
            ${config.fields.map(field => `
              <div class="form-group">
                <label for="${field.id}">${field.label}</label>
                <input
                  type="${field.type}"
                  id="${field.id}"
                  name="${field.id}"
                  placeholder="${field.placeholder}"
                  required
                  autocomplete="${field.type === 'password' ? 'current-password' : 'off'}"
                />
              </div>
            `).join('')}

            ${config.showForgotPassword ? `
              <div class="forgot-password">
                <a href="#" id="forgotPasswordLink">Forgot password?</a>
              </div>
            ` : ''}

            <button type="submit" class="btn-primary btn-login">Sign In</button>

            <div id="loginError" style="display: none; color: #ef4444; font-size: 0.8rem; margin-top: 0.75rem; padding: 0.6rem; background: rgba(239, 68, 68, 0.1); border-radius: 0.4rem;"></div>
          </form>

          <div class="login-footer">
            <p>Senku Platform v1.0</p>
          </div>
        </div>
      </div>
    </div>
  `;

  // Attach back button handler
  container.querySelector('#backToRoleBtn').addEventListener('click', () => {
    window.location.hash = '#role-select';
    Router.navigate('#role-select');
  });

  // Attach form handler
  const loginForm = container.querySelector('#loginForm');
  const errorDiv = container.querySelector('#loginError');

  loginForm.addEventListener('submit', (e) => {
    e.preventDefault();

    let identifier, password;

    if (role === 'admin') {
      identifier = loginForm.querySelector('#username').value;
      password = loginForm.querySelector('#password').value;
    } else if (role === 'teacher') {
      identifier = loginForm.querySelector('#email').value;
      password = loginForm.querySelector('#password').value;
    } else if (role === 'class') {
      identifier = loginForm.querySelector('#classname').value;
      password = loginForm.querySelector('#password').value;
    }

    performLogin(role, identifier, password, errorDiv);
  });

  // Forgot password handler (teacher only)
  if (config.showForgotPassword) {
    const forgotLink = container.querySelector('#forgotPasswordLink');
    if (forgotLink) {
      forgotLink.addEventListener('click', (e) => {
        e.preventDefault();
        showForgotPasswordModal();
      });
    }
  }
}

/**
 * Perform login based on role
 */
function performLogin(role, identifier, password, errorDiv) {
  // Authenticate
  const user = AuthService.login(role, identifier, password);

  if (!user) {
    errorDiv.style.display = 'block';
    errorDiv.textContent = '❌ Invalid credentials. Please try again.';
    return;
  }

  // Set app state
  setUser(
    user.id,
    user.role,
    user.displayName,
    user.assignedClasses || [],
    user.classId || null
  );

  // Initialize data
  DataService.initializeSeedData();

  // Redirect to dashboard
  Router.redirectToDashboard();
}

/**
 * Show forgot password modal (teacher only)
 */
function showForgotPasswordModal() {
  const existingModal = document.getElementById('forgotPasswordModal');
  if (existingModal) existingModal.remove();

  const modal = document.createElement('div');
  modal.id = 'forgotPasswordModal';
  modal.className = 'modal-overlay';
  modal.innerHTML = `
    <div class="modal-container">
      <div class="modal-header">
        <h3>Forgot Password</h3>
        <button class="modal-close" onclick="document.getElementById('forgotPasswordModal').remove()">×</button>
      </div>
      <div class="modal-body">
        <p>Password resets are managed by the administrator.</p>
        <p style="margin-top: 1rem;">Please contact your admin to get a temporary password. You can change it after logging in from your profile settings.</p>
      </div>
      <div class="modal-footer">
        <button class="btn-secondary" onclick="document.getElementById('forgotPasswordModal').remove()">Close</button>
      </div>
    </div>
  `;
  document.body.appendChild(modal);
}

// Export
if (typeof module !== 'undefined' && module.exports) {
  module.exports = renderLoginView;
}
