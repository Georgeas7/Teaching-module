// ===================================
// ROLE SELECTION VIEW
// ===================================

/**
 * Entry point for authentication flow
 * User selects their role before seeing the sign-in form
 */
function renderRoleSelectionView(container) {
  container.innerHTML = `
    <div class="auth-layout">
      <div class="role-selection-container">
        <div class="auth-brand">
          <svg width="64" height="64" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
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
          <h1>Senku</h1>
          <p>Autonomous AI Classroom Platform</p>
        </div>

        <div class="role-selection-prompt">
          <h2>Select Your Role</h2>
          <p>Choose how you want to sign in</p>
        </div>

        <div class="role-cards">
          <button class="role-card" data-role="admin">
            <div class="role-icon">
              <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M12 2L2 7L12 12L22 7L12 2Z"/>
                <path d="M2 17L12 22L22 17"/>
                <path d="M2 12L12 17L22 12"/>
              </svg>
            </div>
            <div class="role-text">
              <h3>Admin</h3>
              <p>Manage teachers, classes, and platform</p>
            </div>
          </button>

          <button class="role-card" data-role="teacher">
            <div class="role-icon">
              <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
                <circle cx="12" cy="7" r="4"/>
              </svg>
            </div>
            <div class="role-text">
              <h3>Teacher</h3>
              <p>Manage classes and create AI sessions</p>
            </div>
          </button>

          <button class="role-card" data-role="class">
            <div class="role-icon">
              <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <rect x="3" y="4" width="18" height="18" rx="2" ry="2"/>
                <line x1="16" y1="2" x2="16" y2="6"/>
                <line x1="8" y1="2" x2="8" y2="6"/>
                <line x1="3" y1="10" x2="21" y2="10"/>
              </svg>
            </div>
            <div class="role-text">
              <h3>Class</h3>
              <p>Access dashboard and live sessions</p>
            </div>
          </button>
        </div>

        <div class="auth-footer">
          <p>Senku Platform v1.0</p>
        </div>
      </div>
    </div>
  `;

  // Attach role selection handlers
  container.querySelectorAll('.role-card').forEach(card => {
    card.addEventListener('click', () => {
      const role = card.getAttribute('data-role');
      const targetHash = `#login/${role}`;
      window.location.hash = targetHash;
      Router.navigate(targetHash);
    });
  });
}

// Export
if (typeof module !== 'undefined' && module.exports) {
  module.exports = renderRoleSelectionView;
}
