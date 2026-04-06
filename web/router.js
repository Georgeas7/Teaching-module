// ===================================
// HASH-BASED ROUTER WITH ROLE GUARDS
// ===================================

const Router = {
  // Current route
  currentRoute: null,
  currentHash: '#role-select',
  isNavigating: false, // Prevent double navigation

  // Route handlers map
  routes: {
    'role-select': { view: null, roles: ['public'], title: 'Select Role' },
    'login': { view: null, roles: ['public'], title: 'Sign In' },
    'admin': { view: null, roles: ['admin'], title: 'Admin Dashboard' },
    'admin-class': { view: null, roles: ['admin'], title: 'Class Management' },
    'admin-sessions': { view: null, roles: ['admin'], title: 'Class Sessions' },
    'teacher': { view: null, roles: ['teacher'], title: 'Teacher Dashboard' },
    'teacher-class': { view: null, roles: ['teacher'], title: 'Class Workspace' },
    'teacher-class-students': { view: null, roles: ['teacher'], title: 'Class Students' },
    'teacher-profile': { view: null, roles: ['teacher'], title: 'Profile' },
    'class': { view: null, roles: ['class'], title: 'Class Dashboard' },
    'live': { view: null, roles: ['teacher', 'class'], title: 'Live Session' },
    'session': { view: null, roles: ['admin', 'teacher', 'class'], title: 'Session Details' }
  },

  /**
   * Register route handler
   */
  register(routePath, viewModule, roles, title) {
    if (routePath in this.routes) {
      this.routes[routePath].view = viewModule;
      this.routes[routePath].roles = roles;
      this.routes[routePath].title = title;
    }
  },

  /**
   * Check if user has access to route
   */
  canAccessRoute(routeName, role) {
    const route = this.routes[routeName];
    if (!route) return false;

    // Public routes (login) allowed for anyone
    if (route.roles.includes('public')) return true;

    // Protected routes require matching role
    if (!role) return false;
    return route.roles.includes(role);
  },

  /**
   * Navigate to route
   */
  navigate(hash, fromPopState = false) {
    // Prevent re-entrant calls
    if (this.isNavigating) return;
    this.isNavigating = true;

    try {
      // Remove leading # if present
      const cleanHash = hash.startsWith('#') ? hash.substring(1) : hash;
      const parts = cleanHash.split('/');
      const routeName = parts[0];
      const params = {};

      // Handle different route patterns
      if (routeName === 'login' && parts[1]) {
        params.role = parts[1]; // login/admin, login/teacher, login/class
      } else if (routeName === 'teacher-class' && parts[1]) {
        params.id = parts[1]; // teacher-class/id or teacher-class/id/students
        if (parts[2] === 'students') {
          params.subpage = 'students';
        }
      } else if (routeName === 'admin-class' && parts[1]) {
        params.id = parts[1];
        if (parts[2] === 'sessions') {
          params.subpage = 'sessions';
        }
      } else if (parts[1]) {
        params.id = parts[1]; // Other routes with ID params
      }

      // Determine the actual route key
      let routeKey = routeName;
      if (routeName === 'teacher-class' && params.subpage === 'students') {
        routeKey = 'teacher-class-students';
      } else if (routeName === 'admin-class' && params.subpage === 'sessions') {
        routeKey = 'admin-sessions';
      }

      // Toggle auth-mode class on body for auth pages
      const isAuthPage = routeKey === 'login' || routeKey === 'role-select';
      if (isAuthPage) {
        document.body.classList.add('auth-mode');
      } else {
        document.body.classList.remove('auth-mode');
      }

      // Check authentication - only redirect if not logged in AND not on public page
      if (!appState.isLoggedIn && routeKey !== 'login' && routeKey !== 'role-select') {
        console.log('[Router] Not logged in, redirecting to role-select');
        this.isNavigating = false;
        window.location.hash = '#role-select';
        return;
      }

      // If logged in and trying to access login/role-select, redirect to dashboard
      if (appState.isLoggedIn && isAuthPage) {
        console.log('[Router] Already logged in, redirecting to dashboard');
        this.isNavigating = false;
        this.redirectToDashboard();
        return;
      }

      // Check role access
      if (!this.canAccessRoute(routeKey, appState.role)) {
        console.warn(`[Router] Access denied to ${routeKey} for role ${appState.role}`);
        this.isNavigating = false;
        this.redirectToDashboard();
        return;
      }

      // Load and render view
      this.currentRoute = routeKey;
      this.currentHash = `#${cleanHash}`;

      // Update hash without triggering hashchange if needed
      if (!fromPopState && window.location.hash !== `#${cleanHash}`) {
        window.location.hash = `#${cleanHash}`;
      }

      const route = this.routes[routeKey];
      if (route && route.view) {
        this.renderView(route.view, params);
        this.updatePageTitle(route.title);
        this.highlightActiveNav(routeKey);

        // Re-render navbar to hide/show appropriately
        this.updateNavbar();
      }
    } finally {
      this.isNavigating = false;
    }
  },

  /**
   * Go back safely (stays within dashboard)
   */
  goBack() {
    const dashboardMap = {
      'admin': '#admin',
      'teacher': '#teacher',
      'class': '#class'
    };

    const dashboard = dashboardMap[appState.role] || '#role-select';

    // Navigate to parent based on current route
    if (this.currentRoute === 'teacher-class' || this.currentRoute === 'teacher-class-students') {
      this.navigate('#teacher');
    } else if (this.currentRoute === 'admin-class' || this.currentRoute === 'admin-sessions') {
      this.navigate('#admin');
    } else if (this.currentRoute === 'live' || this.currentRoute === 'session') {
      this.navigate(dashboard);
    } else {
      // Already at dashboard
    }
  },

  /**
   * Update navbar visibility
   */
  updateNavbar() {
    const navbarContainer = document.getElementById('navbarContainer');
    if (navbarContainer) {
      navbarContainer.innerHTML = '';
      const navbar = createNavbar();
      navbarContainer.appendChild(navbar);
    }
  },

  /**
   * Render view to main content area
   */
  renderView(viewModule, params = {}) {
    const mainContent = document.getElementById('mainContent');
    if (!mainContent) {
      console.error('[Router] Main content container not found');
      return;
    }

    // Clear existing content
    mainContent.innerHTML = '';

    // Call view render function
    if (typeof viewModule === 'function') {
      try {
        viewModule(mainContent, params);
      } catch (error) {
        console.error('[Router] Error rendering view:', error);
        mainContent.innerHTML = `
          <div style="padding: 2rem; text-align: center; color: var(--text-secondary);">
            <p>Error loading view: ${error.message}</p>
          </div>
        `;
      }
    }
  },

  /**
   * Update page title
   */
  updatePageTitle(title) {
    document.title = `${title} - Senku`;
  },

  /**
   * Highlight active nav item
   */
  highlightActiveNav(routeKey) {
    // Clear previous active state
    document.querySelectorAll('[data-route]').forEach(el => {
      el.classList.remove('active');
    });

    // Highlight new active route
    const navItem = document.querySelector(`[data-route="${routeKey}"]`);
    if (navItem) {
      navItem.classList.add('active');
    }
  },

  /**
   * Redirect to appropriate dashboard based on role
   */
  redirectToDashboard() {
    if (!appState.isLoggedIn) {
      this.navigate('#role-select');
      return;
    }

    let targetHash;
    switch (appState.role) {
      case 'admin':
        targetHash = '#admin';
        break;
      case 'teacher':
        targetHash = '#teacher';
        break;
      case 'class':
        targetHash = '#class';
        break;
      default:
        targetHash = '#role-select';
    }

    this.navigate(targetHash);
  },

  /**
   * Initialize router
   */
  init() {
    // Handle hash change (browser back/forward)
    window.addEventListener('hashchange', () => {
      const hash = window.location.hash || '#role-select';
      // Only navigate if hash is different from what we already processed
      if (hash !== this.currentHash) {
        this.navigate(hash, true);
      }
    });

    // Initial route
    const initialHash = window.location.hash || '#role-select';
    this.navigate(initialHash);
  }
};

// Export
if (typeof module !== 'undefined' && module.exports) {
  module.exports = Router;
}
