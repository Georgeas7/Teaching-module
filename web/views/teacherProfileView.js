// ===================================
// TEACHER PROFILE VIEW
// ===================================

function renderTeacherProfileView(container) {
  const teacher = appState.teachers.find(t => t.id === appState.user.id);

  if (!teacher) {
    container.innerHTML = '<div class="empty-state"><h3>Profile not found</h3></div>';
    return;
  }

  container.innerHTML = `
    <div style="background: linear-gradient(135deg, var(--bg-primary) 0%, var(--bg-secondary) 100%); min-height: 100vh; padding: 2rem;">
      <!-- Header -->
      <div style="margin-bottom: 3rem;">
        <button class="btn-secondary" onclick="Router.navigate('#teacher')" style="margin-bottom: 1.5rem; background: rgba(102, 126, 234, 0.2); border: 1px solid var(--primary-color); color: var(--text-primary); padding: 0.75rem 1.5rem; border-radius: 0.5rem; font-weight: 500; cursor: pointer; transition: all 0.2s ease;">← Back to Dashboard</button>
        <h1 style="color: var(--text-primary); font-size: 2.5rem; margin: 0.5rem 0;">Profile</h1>
        <p style="color: var(--text-secondary); font-size: 1.1rem;">Manage your account</p>
      </div>

      <!-- Main Content Container -->
      <div style="max-width: 700px; display: flex; flex-direction: column; gap: 2rem;">

        <!-- Profile Information Card -->
        <div style="background: var(--bg-card); border: 1px solid var(--border-color); border-radius: 1rem; padding: 2rem; backdrop-filter: blur(10px);">
          <div style="margin-bottom: 1.5rem;">
            <h2 style="color: var(--text-primary); font-size: 1.5rem; margin: 0;">Profile Information</h2>
          </div>

          <div style="display: flex; flex-direction: column; gap: 1.5rem;">
            <!-- Name -->
            <div style="border-bottom: 1px solid var(--border-color); padding-bottom: 1.5rem;">
              <span style="display: block; font-weight: 600; color: var(--text-secondary); margin-bottom: 0.5rem; font-size: 0.9rem;">Name</span>
              <span style="display: block; color: var(--text-primary); font-size: 1.1rem; font-weight: 500;">${teacher.name}</span>
            </div>

            <!-- Email -->
            <div style="border-bottom: 1px solid var(--border-color); padding-bottom: 1.5rem;">
              <span style="display: block; font-weight: 600; color: var(--text-secondary); margin-bottom: 0.5rem; font-size: 0.9rem;">Email</span>
              <span style="display: block; color: var(--text-primary); font-size: 1.1rem; font-weight: 500;">${teacher.email}</span>
            </div>

            <!-- Username -->
            <div style="border-bottom: 1px solid var(--border-color); padding-bottom: 1.5rem;">
              <span style="display: block; font-weight: 600; color: var(--text-secondary); margin-bottom: 0.5rem; font-size: 0.9rem;">Username</span>
              <span style="display: block; color: var(--text-primary); font-size: 1.1rem; font-weight: 500;">${teacher.username}</span>
            </div>

            <!-- Assigned Classes -->
            <div>
              <span style="display: block; font-weight: 600; color: var(--text-secondary); margin-bottom: 0.5rem; font-size: 0.9rem;">Assigned Classes</span>
              <span style="display: block; color: var(--text-primary); font-size: 1.1rem; font-weight: 500;">${teacher.assignedClasses.map(cId => {
                const cls = appState.classes.find(c => c.id === cId);
                return cls ? cls.name : cId;
              }).join(', ') || 'None'}</span>
            </div>
          </div>

          <p style="margin-top: 1.5rem; padding-top: 1.5rem; border-top: 1px solid var(--border-color); font-size: 0.85rem; color: var(--text-secondary);">📝 Profile information is managed by administrators. Contact your admin to make changes.</p>
        </div>

        <!-- Password Reset Card -->
        <div style="background: var(--bg-card); border: 1px solid var(--border-color); border-radius: 1rem; padding: 2rem; backdrop-filter: blur(10px);">
          <div style="margin-bottom: 1.5rem;">
            <h2 style="color: var(--text-primary); font-size: 1.5rem; margin: 0;">🔐 Reset Password</h2>
          </div>

          <form id="changePasswordForm">
            <!-- New Password -->
            <div style="margin-bottom: 1.5rem;">
              <label for="newPassword" style="display: block; font-weight: 600; color: var(--text-primary); margin-bottom: 0.5rem;">New Password</label>
              <input
                type="password"
                id="newPassword"
                placeholder="Enter new password"
                required
                style="width: 100%; padding: 0.75rem; border: 1px solid var(--border-color); background: rgba(255, 255, 255, 0.05); color: var(--text-primary); border-radius: 0.5rem; font-family: inherit;"
              />
              <div id="passwordValidation" style="font-size: 0.85rem; margin-top: 0.5rem; display: none;"></div>
            </div>

            <!-- Confirm Password -->
            <div style="margin-bottom: 1.5rem;">
              <label for="confirmPassword" style="display: block; font-weight: 600; color: var(--text-primary); margin-bottom: 0.5rem;">Confirm Password</label>
              <input
                type="password"
                id="confirmPassword"
                placeholder="Confirm new password"
                required
                style="width: 100%; padding: 0.75rem; border: 1px solid var(--border-color); background: rgba(255, 255, 255, 0.05); color: var(--text-primary); border-radius: 0.5rem; font-family: inherit;"
              />
              <div id="confirmValidation" style="font-size: 0.85rem; margin-top: 0.5rem;"></div>
            </div>

            <!-- Password Requirements Box -->
            <div style="font-size: 0.85rem; color: var(--text-secondary); margin: 1.5rem 0; padding: 1.25rem; background: rgba(102, 126, 234, 0.1); border-left: 4px solid var(--primary-color); border-radius: 0.5rem;">
              <p style="margin: 0 0 0.75rem 0; font-weight: 600; color: var(--text-primary);"><strong>🔐 Password requirements:</strong></p>
              <p style="margin: 0.25rem 0;">• Minimum 8 characters</p>
              <p style="margin: 0.25rem 0;">• At least one letter (a-z or A-Z)</p>
              <p style="margin: 0.25rem 0;">• At least one number (0-9)</p>
            </div>

            <!-- Submit Button -->
            <button type="submit" class="btn-primary" id="changePasswordBtn" style="width: 100%; background: var(--primary-gradient); color: white; border: none; padding: 0.875rem 2rem; border-radius: 0.5rem; font-weight: 600; cursor: pointer; font-size: 1rem;">Update Password</button>

            <!-- Error Message -->
            <div id="passwordError" style="display: none; color: #ff6b6b; margin-top: 1rem; padding: 1rem; background: rgba(255, 107, 107, 0.1); border-left: 4px solid #ff6b6b; border-radius: 0.5rem;"></div>

            <!-- Success Message -->
            <div id="passwordSuccess" style="display: none; color: #51cf66; margin-top: 1rem; padding: 1rem; background: rgba(81, 207, 102, 0.1); border-left: 4px solid #51cf66; border-radius: 0.5rem;"></div>
          </form>
        </div>

      </div>
    </div>
  `;

  // Setup password validation and submission
  setupPasswordReset(container, teacher);
}

function setupPasswordReset(container, teacher) {
  const passwordForm = container.querySelector('#changePasswordForm');
  const newPasswordInput = container.querySelector('#newPassword');
  const confirmPasswordInput = container.querySelector('#confirmPassword');
  const passwordValidation = container.querySelector('#passwordValidation');
  const confirmValidation = container.querySelector('#confirmValidation');
  const errorDiv = container.querySelector('#passwordError');
  const successDiv = container.querySelector('#passwordSuccess');
  const changePasswordBtn = container.querySelector('#changePasswordBtn');

  // Check if password has already been reset
  const hasResetPassword = teacher.passwordResetDate !== undefined && teacher.passwordResetDate !== null;

  if (hasResetPassword) {
    // Disable the form if password already reset
    passwordForm.style.opacity = '0.6';
    passwordForm.style.pointerEvents = 'none';
    errorDiv.style.display = 'block';
    errorDiv.innerHTML = `
      <strong>🔒 Password Reset Locked</strong><br/>
      You have already reset your password. For security reasons, you can only reset your password once. If you need to reset it again, please contact your administrator.
    `;
    return;
  }

  // Real-time password validation
  newPasswordInput.addEventListener('input', () => {
    const password = newPasswordInput.value;
    validatePasswordCriteria(password, passwordValidation);
    updateConfirmValidation();
  });

  // Real-time confirm password validation
  confirmPasswordInput.addEventListener('input', () => {
    updateConfirmValidation();
  });

  function updateConfirmValidation() {
    if (confirmPasswordInput.value) {
      if (newPasswordInput.value === confirmPasswordInput.value) {
        confirmValidation.textContent = '✓ Passwords match';
        confirmValidation.style.color = '#51cf66';
        confirmValidation.style.display = 'block';
      } else {
        confirmValidation.textContent = '✗ Passwords do not match';
        confirmValidation.style.color = '#ff6b6b';
        confirmValidation.style.display = 'block';
      }
    } else {
      confirmValidation.style.display = 'none';
    }
  }

  passwordForm.addEventListener('submit', (e) => {
    e.preventDefault();

    const newPassword = newPasswordInput.value;
    const confirmPassword = confirmPasswordInput.value;

    errorDiv.style.display = 'none';
    successDiv.style.display = 'none';

    // Validation
    if (!isPasswordValid(newPassword)) {
      errorDiv.textContent = 'Password does not meet requirements';
      errorDiv.style.display = 'block';
      return;
    }

    if (newPassword !== confirmPassword) {
      errorDiv.textContent = 'Passwords do not match';
      errorDiv.style.display = 'block';
      return;
    }

    // Update password and mark as reset
    AuthService.updateTeacherPassword(teacher.id, newPassword);

    // Mark password as reset
    setTeacher({
      ...teacher,
      passwordResetDate: new Date().toISOString()
    });

    successDiv.innerHTML = `
      <strong>✓ Password Reset Successfully!</strong><br/>
      <small>Your password has been updated. Please use your new password for your next login.</small><br/><br/>
      <small style="color: var(--text-secondary);">Note: For security reasons, you can only reset your password once. Contact your administrator for further password changes.</small>
    `;
    successDiv.style.display = 'block';
    passwordForm.style.opacity = '0.6';
    passwordForm.style.pointerEvents = 'none';
    passwordForm.reset();
    passwordValidation.style.display = 'none';
    confirmValidation.style.display = 'none';

    // Disable the button after successful reset
    changePasswordBtn.disabled = true;
    changePasswordBtn.style.opacity = '0.5';
    changePasswordBtn.style.cursor = 'not-allowed';

    setTimeout(() => {
      successDiv.style.display = 'none';
    }, 7000);
  });
}

function validatePasswordCriteria(password, validationEl) {
  const criteria = {
    minLength: password.length >= 8,
    hasLetter: /[a-zA-Z]/.test(password),
    hasNumber: /\d/.test(password)
  };

  const allValid = criteria.minLength && criteria.hasLetter && criteria.hasNumber;

  if (password.length === 0) {
    validationEl.style.display = 'none';
    return;
  }

  validationEl.style.display = 'block';
  let statusText = '';

  if (allValid) {
    statusText = '✓ Password valid';
    validationEl.style.color = '#51cf66';
  } else {
    const missing = [];
    if (!criteria.minLength) missing.push('8+ chars');
    if (!criteria.hasLetter) missing.push('letter');
    if (!criteria.hasNumber) missing.push('number');
    statusText = `✗ Missing: ${missing.join(', ')}`;
    validationEl.style.color = '#ff6b6b';
  }

  validationEl.textContent = statusText;
}

function isPasswordValid(password) {
  return password.length >= 8 &&
         /[a-zA-Z]/.test(password) &&
         /\d/.test(password);
}

// Export
if (typeof module !== 'undefined' && module.exports) {
  module.exports = renderTeacherProfileView;
}
