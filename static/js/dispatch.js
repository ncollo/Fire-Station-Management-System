(() => {
  'use strict';

  const form = document.querySelector('#incident-form');
  const button = document.querySelector('#dispatch-button');
  const formAlert = document.querySelector('#form-alert');
  const rows = document.querySelector('#incident-rows');
  const timer = document.querySelector('#dispatch-timer');
  const timerState = document.querySelector('#timer-state');
  const progress = document.querySelector('#timer-progress');
  const crewSummary = document.querySelector('#crew-summary');
  const timers = { interval: null, startedAt: null };

  const text = (value, fallback = '—') => value === undefined || value === null || value === '' ? fallback : String(value);
  const first = (object, keys, fallback = undefined) => keys.reduce((value, key) => value ?? object?.[key], undefined) ?? fallback;
  const showAlert = (element, message, kind = 'error') => { element.textContent = message; element.className = `alert ${kind}`; element.hidden = false; };
  const hideAlert = element => { element.hidden = true; element.textContent = ''; };

  function validate() {
    let valid = true;
    ['location', 'incident-type', 'severity'].forEach(id => {
      const field = document.getElementById(id);
      const error = document.getElementById(`${id}-error`);
      field.classList.remove('invalid'); error.textContent = '';
      if (!field.value.trim()) { field.classList.add('invalid'); error.textContent = 'This field is required.'; valid = false; }
    });
    if (!valid) { document.querySelector('.invalid')?.focus(); showAlert(formAlert, 'Please complete the required incident information.'); }
    return valid;
  }

  function setTimerState(state, message) { timer.dataset.state = state; timerState.textContent = message; }
  function renderTimer() {
    if (!timers.startedAt) return;
    const elapsed = Math.max(0, (performance.now() - timers.startedAt) / 1000);
    const seconds = Math.floor(elapsed);
    timer.textContent = `${String(Math.floor(seconds / 60)).padStart(2, '0')}:${String(seconds % 60).padStart(2, '0')}`;
    progress.style.width = `${Math.min(100, (elapsed / 60) * 100)}%`;
    progress.className = elapsed >= 60 ? 'overdue' : elapsed >= 45 ? 'warning' : '';
    setTimerState(elapsed >= 60 ? 'overdue' : elapsed >= 45 ? 'warning' : 'active', elapsed >= 60 ? '60-second target exceeded' : 'Awaiting dispatch confirmation');
  }
  function startTimer() { if (timers.interval) return; timers.startedAt = performance.now(); setTimerState('active', 'Awaiting dispatch confirmation'); timers.interval = window.setInterval(renderTimer, 250); renderTimer(); }
  function stopTimer(durationSeconds, success = true) {
    if (timers.interval) window.clearInterval(timers.interval);
    timers.interval = null; const duration = Number.isFinite(Number(durationSeconds)) ? Number(durationSeconds) : ((performance.now() - timers.startedAt) / 1000);
    const seconds = Math.max(0, Math.round(duration)); timer.textContent = `${String(Math.floor(seconds / 60)).padStart(2, '0')}:${String(seconds % 60).padStart(2, '0')}`;
    progress.style.width = `${Math.min(100, (seconds / 60) * 100)}%`; progress.className = seconds > 60 ? 'overdue' : '';
    setTimerState(seconds <= 60 && success ? 'success' : 'overdue', success ? (seconds <= 60 ? 'Dispatch confirmed within target' : 'Dispatch confirmed after target') : 'Dispatch attempt failed');
  }

  function displayCrew(data) {
    const recommended = first(data, ['recommended_crew', 'recommendedCrew', 'crew_recommendation']);
    const assigned = first(data, ['assigned_crew', 'assignedCrew']);
    const station = first(data, ['assigned_station', 'station']);
    const status = first(data, ['deployment_status', 'status']);
    if (![recommended, assigned, station, status].some(Boolean)) { crewSummary.hidden = true; return; }
    crewSummary.hidden = false;
    document.querySelector('#recommended-crew').textContent = text(recommended);
    document.querySelector('#assigned-crew').textContent = text(assigned);
    document.querySelector('#assigned-station').textContent = text(station);
    document.querySelector('#deployment-status').textContent = text(status);
  }

  function incidentRow(incident) {
    const tr = document.createElement('tr');
    const values = [first(incident, ['id', 'incident_id']), first(incident, ['location', 'incident_location']), first(incident, ['incident_type', 'type']), incident.severity, first(incident, ['created_at', 'logged_at', 'timestamp']), first(incident, ['assigned_crew', 'recommended_crew', 'status'])];
    values.forEach((value, index) => { const td = document.createElement('td'); td.textContent = text(value); if (index === 5) { const status = document.createElement('span'); status.className = 'status status-pending'; status.textContent = text(value); td.textContent = ''; td.append(status); } tr.append(td); });
    return tr;
  }

  async function loadIncidents() {
    rows.innerHTML = '<tr><td colspan="6" class="table-message">Loading incidents…</td></tr>';
    try {
      const response = await fetch('/api/incidents', { headers: { Accept: 'application/json' } });
      if (!response.ok) throw new Error(response.status === 404 ? 'The incident API is not available yet.' : `Unable to load incidents (HTTP ${response.status}).`);
      const payload = await response.json(); const incidents = Array.isArray(payload) ? payload : (payload.incidents || payload.data || []);
      rows.replaceChildren();
      if (!incidents.length) { rows.innerHTML = '<tr><td colspan="6" class="table-message">No emergency calls have been logged.</td></tr>'; return; }
      incidents.forEach(incident => rows.append(incidentRow(incident)));
    } catch (error) { rows.innerHTML = '<tr><td colspan="6" class="table-message">Incident list unavailable. Check the backend connection and try again.</td></tr>'; showAlert(document.querySelector('#list-alert'), error.message); }
  }

  form.addEventListener('submit', async event => {
    event.preventDefault(); hideAlert(formAlert); if (!validate() || button.disabled) return;
    button.disabled = true; button.classList.add('loading'); startTimer();
    const payload = { location: document.querySelector('#location').value.trim(), incident_type: document.querySelector('#incident-type').value, severity: document.querySelector('#severity').value, details: document.querySelector('#details').value.trim() };
    try {
      const response = await fetch('/api/incidents', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(payload) });
      let data = {}; try { data = await response.json(); } catch (_) { /* Empty error responses are handled by status. */ }
      if (response.status === 400) throw new Error(data.message || 'The incident information was rejected. Check the fields and try again.');
      if (response.status === 409) throw new Error(data.message || 'No available crew can be assigned to this incident.');
      if (!response.ok) throw new Error(data.message || `Dispatch failed (HTTP ${response.status}).`);
      displayCrew(data); stopTimer(first(data, ['dispatch_duration_seconds', 'dispatch_duration']), true); showAlert(formAlert, 'Emergency incident registered and dispatch confirmed.', 'success'); form.reset(); await loadIncidents();
    } catch (error) { stopTimer(undefined, false); showAlert(formAlert, error.message || 'Network error. Please try again.'); }
    finally { button.disabled = false; button.classList.remove('loading'); }
  });

  document.querySelector('#refresh-button').addEventListener('click', loadIncidents);
  loadIncidents();
})();
