// ===================================
// REUSABLE COMPONENTS LIBRARY
// ===================================

// ===== CARD COMPONENT =====
function createCard(options = {}) {
  const card = document.createElement('div');
  card.className = `card ${options.className || ''}`;

  if (options.title) {
    const header = document.createElement('div');
    header.className = 'card-header';
    if (typeof options.title === 'string') {
      header.innerHTML = `<h3>${options.title}</h3>`;
    } else {
      header.appendChild(options.title);
    }
    card.appendChild(header);
  }

  if (options.content) {
    const body = document.createElement('div');
    body.className = 'card-content';
    if (typeof options.content === 'string') {
      body.innerHTML = options.content;
    } else {
      body.appendChild(options.content);
    }
    card.appendChild(body);
  }

  if (options.footer) {
    const footer = document.createElement('div');
    footer.className = 'card-footer';
    if (typeof options.footer === 'string') {
      footer.innerHTML = options.footer;
    } else {
      footer.appendChild(options.footer);
    }
    card.appendChild(footer);
  }

  return card;
}

// ===== STATUS BADGE COMPONENT =====
function createBadge(status) {
  const badge = document.createElement('span');
  badge.className = `badge badge-${status}`;

  const labels = {
    'live': '🔴 Live',
    'upcoming': '⏰ Upcoming',
    'completed': '✓ Completed',
    'cancelled': '✕ Cancelled',
    'online': '● Online',
    'offline': '● Offline'
  };

  badge.textContent = labels[status] || status;
  return badge;
}

// ===== BUTTON COMPONENT =====
function createButton(text, options = {}) {
  const btn = document.createElement('button');
  btn.className = `btn ${options.className || 'btn-primary'}`;
  btn.textContent = text;

  if (options.onclick) btn.onclick = options.onclick;
  if (options.disabled) btn.disabled = true;
  if (options.id) btn.id = options.id;
  if (options.type) btn.type = options.type;

  return btn;
}

// ===== OVERVIEW STAT CARD =====
function createStatCard(label, value, icon = '📊') {
  const card = document.createElement('div');
  card.className = 'stat-card';
  card.innerHTML = `
    <div class="stat-icon">${icon}</div>
    <div class="stat-content">
      <div class="stat-label">${label}</div>
      <div class="stat-value">${value}</div>
    </div>
  `;
  return card;
}

// ===== EMPTY STATE =====
function createEmptyState(title, message, icon = '📭') {
  const container = document.createElement('div');
  container.className = 'empty-state';
  container.innerHTML = `
    <div class="empty-icon">${icon}</div>
    <h3 class="empty-title">${title}</h3>
    <p class="empty-message">${message}</p>
  `;
  return container;
}

// ===== LOADING SPINNER =====
function createSpinner(size = 'md') {
  const spinner = document.createElement('div');
  spinner.className = `spinner spinner-${size}`;
  return spinner;
}

// ===== MODAL COMPONENT =====
function createModal(options = {}) {
  const modal = document.createElement('div');
  modal.className = 'modal-overlay';

  const modalContent = document.createElement('div');
  modalContent.className = 'modal-content';

  if (options.title) {
    const header = document.createElement('div');
    header.className = 'modal-header';
    const titleEl = document.createElement('h2');
    titleEl.textContent = options.title;
    header.appendChild(titleEl);

    const closeBtn = document.createElement('button');
    closeBtn.className = 'modal-close';
    closeBtn.innerHTML = '&times;';
    closeBtn.onclick = () => modal.remove();
    header.appendChild(closeBtn);

    modalContent.appendChild(header);
  }

  if (options.content) {
    const body = document.createElement('div');
    body.className = 'modal-body';
    if (typeof options.content === 'string') {
      body.innerHTML = options.content;
    } else {
      body.appendChild(options.content);
    }
    modalContent.appendChild(body);
  }

  if (options.actions) {
    const footer = document.createElement('div');
    footer.className = 'modal-footer';
    options.actions.forEach(action => {
      const btn = createButton(action.text, {
        className: action.className || 'btn-primary',
        onclick: action.onclick
      });
      footer.appendChild(btn);
    });
    modalContent.appendChild(footer);
  }

  modal.appendChild(modalContent);

  // Close on overlay click
  modal.addEventListener('click', (e) => {
    if (e.target === modal) modal.remove();
  });

  return modal;
}

// ===== TABLE COMPONENT =====
function createTable(columns, rows, options = {}) {
  const table = document.createElement('table');
  table.className = 'data-table';

  // Header
  const thead = document.createElement('thead');
  const headerRow = document.createElement('tr');
  columns.forEach(col => {
    const th = document.createElement('th');
    th.textContent = col.label;
    headerRow.appendChild(th);
  });
  thead.appendChild(headerRow);
  table.appendChild(thead);

  // Body
  const tbody = document.createElement('tbody');
  rows.forEach(row => {
    const tr = document.createElement('tr');
    columns.forEach(col => {
      const td = document.createElement('td');
      if (col.render) {
        const content = col.render(row);
        if (typeof content === 'string') {
          td.innerHTML = content;
        } else {
          td.appendChild(content);
        }
      } else {
        td.textContent = row[col.key] || '';
      }
      tr.appendChild(td);
    });
    tbody.appendChild(tr);
  });
  table.appendChild(tbody);

  return table;
}

// ===== SIMPLE FORM INPUT =====
function createInput(label, name, options = {}) {
  const group = document.createElement('div');
  group.className = 'form-group';

  if (label) {
    const labelEl = document.createElement('label');
    labelEl.htmlFor = name;
    labelEl.textContent = label;
    group.appendChild(labelEl);
  }

  const input = document.createElement('input');
  input.id = name;
  input.name = name;
  input.type = options.type || 'text';
  input.placeholder = options.placeholder || '';
  input.required = options.required || false;

  if (options.value) input.value = options.value;

  group.appendChild(input);
  return { group, input };
}

// Export
if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    createCard,
    createBadge,
    createButton,
    createStatCard,
    createEmptyState,
    createSpinner,
    createModal,
    createTable,
    createInput
  };
}
