const express = require('express');
const cors = require('cors');
const path = require('path');
const { Agent, setGlobalDispatcher } = require('undici');

setGlobalDispatcher(
  new Agent({
    headersTimeout: 0,
    bodyTimeout: 0,
    connectTimeout: 30000,
  })
);

const app = express();
const PORT = process.env.PORT || 3000;
const BACKEND_URL = (process.env.BACKEND_URL || 'http://127.0.0.1:8000').replace(/\/+$/, '');

app.use(cors());
app.use(express.json());
app.use(express.urlencoded({ extended: true }));
app.use(express.static(path.join(__dirname, 'public')));

app.get('/api/health', async (req, res) => {
  let backendStatus = 'unreachable';
  try {
    const r = await fetch(`${BACKEND_URL}/`);
    if (r.ok) backendStatus = 'online';
  } catch (_) {}

  res.json({
    status: 'ok',
    service: 'McKinsey AI Market Research & Strategy Engine - Frontend Server',
    backendUrl: BACKEND_URL,
    backendStatus,
    timestamp: new Date().toISOString(),
  });
});

app.post('/api/research', async (req, res) => {
  try {
    const {
      researchQuestion,
      targetMarket,
      geography,
      customGeography,
      timeframe,
      competitors,
      perTask,
    } = req.body;

    const errors = {};
    if (!researchQuestion || !researchQuestion.trim()) {
      errors.researchQuestion = 'Research question is required.';
    }
    if (!targetMarket || !targetMarket.trim()) {
      errors.targetMarket = 'Target market is required.';
    }
    if (!geography || !geography.trim()) {
      errors.geography = 'Geography is required.';
    } else if (geography === 'Other' && (!customGeography || !customGeography.trim())) {
      errors.customGeography = 'Please enter a custom country or region.';
    }

    if (Object.keys(errors).length > 0) {
      return res.status(400).json({
        success: false,
        message: 'Server-side validation failed.',
        errors,
      });
    }

    const finalGeography = geography === 'Other' ? customGeography.trim() : geography.trim();
    const competitorNote = competitors && competitors.trim() ? ` Key competitors to consider: ${competitors.trim()}.` : '';
    const enrichedQuestion = `${researchQuestion.trim()}${competitorNote}`;

    const backendRes = await fetch(`${BACKEND_URL}/api/research-jobs`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        question: enrichedQuestion,
        geography: finalGeography,
        timeframe: timeframe || '2026-2030',
        industry: targetMarket.trim(),
        per_task: Number(perTask) || 1,
        extraction_workers: 1,
        support_workers: 1,
      }),
    });

    const data = await backendRes.json();
    if (!backendRes.ok) {
      return res.status(backendRes.status).json({
        success: false,
        message: data.detail || 'Backend research pipeline failed.',
        error: data,
      });
    }

    return res.status(200).json({
      success: true,
      message: 'Research job completed via LangGraph backend.',
      job_id: data.job_id,
      pdf_url: `${BACKEND_URL}/api/reports/${data.job_id}/pdf`,
      data,
    });
  } catch (error) {
    console.error('[API Error]:', error);
    return res.status(502).json({
      success: false,
      message: `Failed to reach FastAPI backend (${BACKEND_URL}): ${error.cause?.code || error.message}`,
      error: error.message,
    });
  }
});

app.get('/api/research-jobs', async (req, res) => {
  try {
    const r = await fetch(`${BACKEND_URL}/api/research-jobs`);
    const data = await r.json();
    return res.status(r.status).json(data);
  } catch (error) {
    return res.status(502).json({ success: false, message: error.message });
  }
});

app.get('/api/reports/:jobId', async (req, res) => {
  try {
    const r = await fetch(`${BACKEND_URL}/api/reports/${encodeURIComponent(req.params.jobId)}`);
    const data = await r.json();
    return res.status(r.status).json(data);
  } catch (error) {
    return res.status(502).json({ success: false, message: error.message });
  }
});

app.get('/api/reports/:jobId/pdf', async (req, res) => {
  try {
    const r = await fetch(`${BACKEND_URL}/api/reports/${encodeURIComponent(req.params.jobId)}/pdf`);
    if (!r.ok) {
      const errData = await r.json().catch(() => ({ detail: 'PDF not found' }));
      return res.status(r.status).json(errData);
    }
    const buf = Buffer.from(await r.arrayBuffer());
    res.setHeader('Content-Type', 'application/pdf');
    res.setHeader('Content-Disposition', `attachment; filename="${req.params.jobId}_strategy_brief.pdf"`);
    return res.send(buf);
  } catch (error) {
    return res.status(502).json({ success: false, message: error.message });
  }
});

app.post('/api/feedback', async (req, res) => {
  try {
    const r = await fetch(`${BACKEND_URL}/api/feedback`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(req.body),
    });
    const data = await r.json();
    return res.status(r.status).json(data);
  } catch (error) {
    return res.status(502).json({ success: false, message: error.message });
  }
});

app.use((req, res) => {
  res.sendFile(path.join(__dirname, 'public', 'index.html'));
});

app.listen(PORT, () => {
  console.log('================================================================');
  console.log(' McKinsey AI Market Research & Strategy Engine (Frontend Server)');
  console.log(` Running locally at: http://localhost:${PORT}`);
  console.log(` Proxying API to FastAPI at: ${BACKEND_URL}`);
  console.log('================================================================');
});
