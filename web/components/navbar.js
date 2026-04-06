// ===================================
// NAVBAR COMPONENT
// ===================================

function createNavbar() {
  // Hide navbar on auth pages
  if (!appState.isLoggedIn) {
    return document.createElement('div'); // Return empty div when not logged in
  }

  const currentHash = window.location.hash || '#role-select';
  const isAuthPage = currentHash.startsWith('#role-select') || currentHash.startsWith('#login');

  if (isAuthPage) {
    return document.createElement('div'); // Return empty div for auth pages
  }

  const navbar = document.createElement('nav');
  navbar.className = 'navbar';

  const navContainer = document.createElement('div');
  navContainer.className = 'nav-container';

  // Brand/Logo
  const brand = document.createElement('div');
  brand.className = 'nav-brand';
  brand.style.cursor = 'pointer';
  brand.onclick = () => Router.redirectToDashboard();

  const brandIcon = document.createElement('div');
  brandIcon.className = 'brand-icon';
  brandIcon.innerHTML = `
    <svg width="32" height="32" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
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
  `;

  const brandText = document.createElement('span');
  brandText.className = 'brand-text';
  brandText.textContent = 'Senku';

  brand.appendChild(brandIcon);
  brand.appendChild(brandText);

  // Navigation links (user greeting for authenticated users)
  const navLinks = document.createElement('div');
  navLinks.className = 'nav-links';

  if (appState.isLoggedIn) {
    const greeting = document.createElement('span');
    greeting.className = 'nav-greeting';
    greeting.textContent = `${appState.user.displayName}`;

    const roleText = document.createElement('span');
    roleText.className = 'nav-role';
    roleText.textContent = `(${appState.role.charAt(0).toUpperCase() + appState.role.slice(1)})`;

    navLinks.appendChild(greeting);
    navLinks.appendChild(document.createTextNode(' '));
    navLinks.appendChild(roleText);
  }

  // Right actions (profile + logout)
  const rightActions = document.createElement('div');
  rightActions.className = 'nav-actions';

  if (appState.isLoggedIn) {
    // Teacher profile icon
    if (appState.role === 'teacher') {
      const profileBtn = document.createElement('button');
      profileBtn.className = 'btn-icon';
      profileBtn.title = 'Profile';
      profileBtn.innerHTML = `
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
          <circle cx="12" cy="7" r="4"/>
        </svg>
      `;
      profileBtn.onclick = () => Router.navigate('#teacher-profile');
      rightActions.appendChild(profileBtn);
    }

    const logoutBtn = document.createElement('button');
    logoutBtn.className = 'btn-logout';
    logoutBtn.textContent = 'Logout';
    logoutBtn.onclick = () => {
      logout();
      Router.navigate('#role-select');
    };

    rightActions.appendChild(logoutBtn);
  }

  navContainer.appendChild(brand);
  navContainer.appendChild(navLinks);
  navContainer.appendChild(rightActions);

  navbar.appendChild(navContainer);
  return navbar;
}

// Export
if (typeof module !== 'undefined' && module.exports) {
  module.exports = { createNavbar };
}
