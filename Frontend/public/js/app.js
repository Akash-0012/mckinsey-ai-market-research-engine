const API_BASE_URL =
  window.API_BASE_URL ||
  'https://mckinsey-research-backend.onrender.com';

document.addEventListener('DOMContentLoaded', () => {
  const researchForm = document.getElementById('researchForm');
  const btnSubmit = document.getElementById('btnSubmit');
  const btnResetForm = document.getElementById('btnResetForm');

  const inputQuestion = document.getElementById('researchQuestion');
  const inputTargetMarket = document.getElementById('targetMarket');
  const selectGeography = document.getElementById('geography');
  const customGeoContainer = document.getElementById('customGeographyContainer');
  const inputCustomGeography = document.getElementById('customGeography');
  const selectTimeframe = document.getElementById('timeframe');
  const inputCompetitors = document.getElementById('competitors');

  const errQuestion = document.getElementById('errResearchQuestion');
  const errTargetMarket = document.getElementById('errTargetMarket');
  const errGeography = document.getElementById('errGeography');
  const errCustomGeography = document.getElementById('errCustomGeography');

  const statusNotification = document.getElementById('statusNotification');
  const statusPlanId = document.getElementById('statusPlanId');
  const statusSummaryGrid = document.getElementById('statusSummaryGrid');

  const navResearch = document.getElementById('navResearch');
  const navSampleReport = document.getElementById('navSampleReport');
  const navMethodology = document.getElementById('navMethodology');
  const infoModal = document.getElementById('infoModal');
  const modalTitle = document.getElementById('modalTitle');
  const modalBody = document.getElementById('modalBody');
  const modalClose = document.getElementById('modalClose');

  selectGeography.addEventListener('change', () => {
    if (selectGeography.value === 'Other') {
      customGeoContainer.classList.remove('hidden');
      inputCustomGeography.focus();
    } else {
      customGeoContainer.classList.add('hidden');
      inputCustomGeography.value = '';
      clearFieldError(inputCustomGeography, errCustomGeography);
    }
    clearFieldError(selectGeography, errGeography);
  });

  function showFieldError(inputEl, errorEl, message) {
    inputEl.classList.add('is-invalid');
    errorEl.textContent = message;
    errorEl.classList.add('visible');
  }

  function clearFieldError(inputEl, errorEl) {
    inputEl.classList.remove('is-invalid');
    errorEl.textContent = '';
    errorEl.classList.remove('visible');
  }

  inputQuestion.addEventListener('input', () => clearFieldError(inputQuestion, errQuestion));
  inputTargetMarket.addEventListener('input', () => clearFieldError(inputTargetMarket, errTargetMarket));
  inputCustomGeography.addEventListener('input', () => clearFieldError(inputCustomGeography, errCustomGeography));

  function validateForm() {
    let isValid = true;
    if (!inputQuestion.value.trim()) {
      showFieldError(inputQuestion, errQuestion, 'Research question is required.');
      isValid = false;
    } else {
      clearFieldError(inputQuestion, errQuestion);
    }

    if (!inputTargetMarket.value.trim()) {
      showFieldError(inputTargetMarket, errTargetMarket, 'Target market is required.');
      isValid = false;
    } else {
      clearFieldError(inputTargetMarket, errTargetMarket);
    }

    if (!selectGeography.value) {
      showFieldError(selectGeography, errGeography, 'Please select a geography.');
      isValid = false;
    } else if (selectGeography.value === 'Other' && !inputCustomGeography.value.trim()) {
      showFieldError(inputCustomGeography, errCustomGeography, 'Please specify custom country or region.');
      isValid = false;
    } else {
      clearFieldError(selectGeography, errGeography);
      clearFieldError(inputCustomGeography, errCustomGeography);
    }
    return isValid;
  }

  function setButtonLoading(text) {
    btnSubmit.innerHTML = `
      <span style="display:inline-block; width:14px; height:14px; border:2px solid rgba(255,255,255,0.3); border-top-color:#fff; border-radius:50%; animation:spin 0.6s linear infinite; margin-right:6px;"></span>
      <span>${escapeHtml(text)}</span>
    `;
  }

  researchForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!validateForm()) return;

    const finalGeo = selectGeography.value === 'Other'
      ? inputCustomGeography.value.trim()
      : selectGeography.value;

    const competitorsText = inputCompetitors.value.trim();
    const fullQuestion = competitorsText
      ? `${inputQuestion.value.trim()} (Focus competitors: ${competitorsText})`
      : inputQuestion.value.trim();

    const payload = {
      question: fullQuestion,
      geography: finalGeo,
      timeframe: selectTimeframe.value,
      industry: inputTargetMarket.value.trim(),
      per_task: 1
    };

    const originalBtnHtml = btnSubmit.innerHTML;
    btnSubmit.disabled = true;
    setButtonLoading('Starting research job...');

    try {
      const startResponse = await fetch(`${API_BASE_URL}/api/research-jobs`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      const startData = await startResponse.json();
      if (!startResponse.ok || !startData.job_id) {
        throw new Error(startData.detail || 'Could not start research job.');
      }

      if (startData.status === 'completed' || startData.report) {
        renderLiveReport(startData, payload, competitorsText);
        return;
      }

      const trackingId = startData.job_id;
      let elapsedSeconds = 0;
      let transientErrors = 0;

      while (elapsedSeconds < 240) {
        await new Promise((resolve) => setTimeout(resolve, 3000));
        elapsedSeconds += 3;
        setButtonLoading(`Running research pipeline... (${elapsedSeconds}s)`);

        try {
          const statusResponse = await fetch(
            `${API_BASE_URL}/api/reports/${encodeURIComponent(trackingId)}`,
            { cache: 'no-store' }
          );

          if (statusResponse.status === 404) {
            throw new Error('Server restarted during processing. Please click Generate again.');
          }

          if (!statusResponse.ok) {
            transientErrors += 1;
            if (transientErrors >= 5) {
              throw new Error('Unable to read job status from server. Please try again.');
            }
            continue;
          }

          const jobResult = await statusResponse.json();
          transientErrors = 0;

          if (jobResult.status === 'completed') {
            renderLiveReport(jobResult, payload, competitorsText);
            return;
          }

          if (jobResult.status === 'failed') {
            throw new Error(jobResult.detail || 'Research pipeline failed.');
          }
        } catch (pollErr) {
          if (String(pollErr.message || '').includes('restarted') || String(pollErr.message || '').includes('failed')) {
            throw pollErr;
          }
          transientErrors += 1;
          if (transientErrors >= 6) {
            throw new Error('Connection interrupted on mobile network. Please keep screen active and try again.');
          }
        }
      }

      throw new Error('Timed out waiting for report. Please try a more specific question.');
    } catch (error) {
      console.error('[Research Error]:', error);
      alert(error.message || 'Could not reach AI Research Server. Please try again.');
    } finally {
      btnSubmit.disabled = false;
      btnSubmit.innerHTML = originalBtnHtml;
    }
  });

  function renderLiveReport(result, payload, competitorsText) {
    const jobId = result.job_id || '';
    const pdfHref = `${API_BASE_URL}/api/reports/${encodeURIComponent(jobId)}/pdf`;
    statusPlanId.innerHTML = `
      Job ID: <strong>${escapeHtml(jobId)}</strong> &bull; Status: <strong>COMPLETED</strong>
      ${jobId ? `<a href="${pdfHref}" target="_blank" rel="noopener noreferrer"
         style="margin-left:14px; padding:6px 12px; background:#0F172A; color:#fff; border-radius:6px; text-decoration:none; font-size:12px; font-weight:600;">
        Download Executive PDF Brief
      </a>` : ''}
    `;

    const report = result.report || {};
    const sections = Array.isArray(report.sections) ? report.sections : [];

    const sectionsHtml = sections.length
      ? sections.map((sec) => {
          const title = escapeHtml(sec.title || 'Section');
          const content = escapeHtml(sec.content || '').replace(/\n/g, '<br>');
          return `
            <div style="grid-column: 1 / -1; margin-top: 10px; padding-top: 10px; border-top: 1px solid #E2E8F0;">
              <span class="summary-field-title" style="color:#0F172A; font-size:13px;">${title}</span>
              <p style="margin-top:4px; line-height:1.55; color:#1E293B;">${content}</p>
            </div>
          `;
        }).join('')
      : `<div style="grid-column: 1 / -1; margin-top: 10px;"><p style="color:#1E293B;">${escapeHtml(report.executive_summary || 'Report generated.')}</p></div>`;

    statusSummaryGrid.innerHTML = `
      <div>
        <span class="summary-field-title">Research Question</span>
        <span class="summary-field-value">${escapeHtml(payload.question)}</span>
      </div>
      <div>
        <span class="summary-field-title">Target Industry & Geography</span>
        <span class="summary-field-value">${escapeHtml(payload.industry)} &bull; ${escapeHtml(payload.geography)}</span>
      </div>
      <div>
        <span class="summary-field-title">Timeframe & Competitors</span>
        <span class="summary-field-value">${escapeHtml(payload.timeframe)} | ${escapeHtml(competitorsText || 'Auto-detected')}</span>
      </div>
      ${sectionsHtml}
    `;

    statusNotification.classList.remove('hidden');
    statusNotification.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  btnResetForm.addEventListener('click', () => {
    researchForm.reset();
    selectGeography.value = '';
    customGeoContainer.classList.add('hidden');
    selectTimeframe.value = 'Last 3 Years (Default)';
    statusNotification.classList.add('hidden');
    clearFieldError(inputQuestion, errQuestion);
    clearFieldError(inputTargetMarket, errTargetMarket);
    clearFieldError(selectGeography, errGeography);
    clearFieldError(inputCustomGeography, errCustomGeography);
    inputQuestion.focus();
  });

  function escapeHtml(str) {
    if (!str) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  navResearch.addEventListener('click', (e) => {
    e.preventDefault();
    setActiveNav(navResearch);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });

  navSampleReport.addEventListener('click', (e) => {
    e.preventDefault();
    setActiveNav(navSampleReport);
    openModal(
      'Sample Strategic Report Preview',
      `
        <p>Connected to the multi-agent market research pipeline:</p>
        <ul style="margin: 12px 0 12px 20px; line-height: 1.8;">
          <li><strong>Market Sizing & TAM:</strong> Multi-source estimates and charts.</li>
          <li><strong>Competitive Landscape:</strong> Verified company claims and comparisons.</li>
          <li><strong>Opportunities & Risks:</strong> Grounded findings with citations.</li>
          <li><strong>Executive PDF Brief:</strong> Downloadable report with evidence appendix.</li>
        </ul>
      `
    );
  });

  navMethodology.addEventListener('click', (e) => {
    e.preventDefault();
    setActiveNav(navMethodology);
    openModal(
      'Consulting Research Methodology',
      `
        <p>The research engine runs structured multi-stage verification:</p>
        <ol style="margin: 12px 0 12px 20px; line-height: 1.8;">
          <li><strong>Planner:</strong> Decomposes the query into focused research tasks.</li>
          <li><strong>Search & Extract:</strong> Collects web evidence and supporting excerpts.</li>
          <li><strong>Validate, Aggregate & Report:</strong> Checks claims, builds charts, and generates a PDF.</li>
        </ol>
      `
    );
  });

  function setActiveNav(selectedItem) {
    [navResearch, navSampleReport, navMethodology].forEach(item => item.classList.remove('active'));
    selectedItem.classList.add('active');
  }

  function openModal(title, content) {
    modalTitle.textContent = title;
    modalBody.innerHTML = content;
    infoModal.classList.remove('hidden');
  }

  modalClose.addEventListener('click', () => {
    infoModal.classList.add('hidden');
    setActiveNav(navResearch);
  });

  infoModal.addEventListener('click', (e) => {
    if (e.target === infoModal) {
      infoModal.classList.add('hidden');
      setActiveNav(navResearch);
    }
  });
});

const styleSheet = document.createElement('style');
styleSheet.textContent = `
  @keyframes spin {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
  }
`;
document.head.appendChild(styleSheet);
