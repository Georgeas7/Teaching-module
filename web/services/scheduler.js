// ===================================
// SESSION SCHEDULER SERVICE
// ===================================

/**
 * Scheduler runs every 3 seconds to:
 * 1. Sync with backend to get latest session states
 * 2. Handle notifications for state changes
 * 3. Auto-redirect on PREPARING/LIVE states
 *
 * Status flow: UPCOMING → PREPARING → LIVE → COMPLETED
 *
 * CRITICAL: Backend is the SINGLE SOURCE OF TRUTH
 * - Frontend does NOT compute or override session status based on time
 * - Frontend only READS status from backend and updates UI
 * - This prevents sessions from being "resurrected" after manual end
 */

const SchedulerService = {
  INTERVAL_MS: 3000, // 3 seconds for real-time sync
  schedulerId: null,
  lastSessionStates: {}, // Track states for notification

  /**
   * Start the scheduler
   */
  start() {
    if (this.schedulerId) {
      console.warn('[Scheduler] Already running');
      return;
    }

    console.log('[Scheduler] Started (interval: 3s, backend-only sync)');

    // Run immediately on start
    this.syncAndCheck();

    // Schedule recurring checks
    this.schedulerId = setInterval(() => {
      this.syncAndCheck();
    }, this.INTERVAL_MS);
  },

  /**
   * Stop the scheduler
   */
  stop() {
    if (this.schedulerId) {
      clearInterval(this.schedulerId);
      this.schedulerId = null;
      console.log('[Scheduler] Stopped');
    }
  },

  /**
   * Sync sessions from backend and check for changes
   * CRITICAL: We do NOT update status based on time - only backend does that
   */
  async syncAndCheck() {
    try {
      // Track old states for notification
      const oldStates = {};
      appState.sessions.forEach(s => {
        oldStates[s.id] = s.status;
      });

      // STEP 1: Sync sessions from backend - this is the SINGLE SOURCE OF TRUTH
      await DataService.syncSessions();

      // STEP 2: Check for state changes and notify (NO local status updates)
      // Backend is responsible for all status transitions
      appState.sessions.forEach(session => {
        const oldState = oldStates[session.id];
        const newState = session.status;

        // Notify on state change
        if (oldState && oldState !== newState) {
          console.log(`[Scheduler] Session state changed: ${session.id}: ${oldState} -> ${newState}`);

          if (newState === 'preparing') {
            this.notifySessionPreparing(session);
          } else if (newState === 'live') {
            this.notifySessionActivated(session);
          } else if (newState === 'completed') {
            this.notifySessionCompleted(session);
          } else if (newState === 'cancelled') {
            this.notifySessionCancelled(session);
          }
        }
      });

    } catch (e) {
      console.error('[Scheduler] Error:', e);
    }
  },

  /**
   * Force immediate sync
   */
  async forceSync() {
    await this.syncAndCheck();
  },

  /**
   * Handle when session is preparing (2 min before start)
   * Silent redirect - no popup notifications
   */
  notifySessionPreparing(session) {
    if (appState.isLoggedIn) {
      const isTeacher = appState.role === 'teacher' && session.teacherId === appState.user.id;
      const isClass = appState.role === 'class' && session.classId === appState.user.classId;

      // Silent auto-redirect for class users (no toast)
      if (isClass) {
        console.log('[Scheduler] Auto-redirecting to teaching page (PREPARING)...');
        Router.navigate(`#live/${session.id}`);
      }
    }
  },

  /**
   * Handle when session becomes live
   * Silent redirect - no popup notifications
   */
  notifySessionActivated(session) {
    if (appState.isLoggedIn) {
      const isTeacher = appState.role === 'teacher' && session.teacherId === appState.user.id;
      const isClass = appState.role === 'class' && session.classId === appState.user.classId;

      // Silent auto-redirect (no toast)
      if (isTeacher || isClass) {
        console.log('[Scheduler] Auto-redirecting to live session...');
        Router.navigate(`#live/${session.id}`);
      }
    }
  },

  /**
   * Handle when session completes - silent
   */
  notifySessionCompleted(session) {
    // Silent - no notifications
    console.log('[Scheduler] Session completed:', session.id);
  },

  /**
   * Handle when session is cancelled - silent
   */
  notifySessionCancelled(session) {
    // Silent - no notifications
    console.log('[Scheduler] Session cancelled:', session.id);
  }
};

// Export
if (typeof module !== 'undefined' && module.exports) {
  module.exports = SchedulerService;
}
