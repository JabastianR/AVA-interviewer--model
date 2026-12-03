/**
 * Mock Live — Node API server (ESM)
 *
 * Runs on port 3001 (Vite dev server on 5173 proxies /api → here).
 *
 * Endpoints:
 *   GET  /api/livekit/token   → generate LiveKit participant JWT
 *   GET  /api/avatars         → proxy LiveAvatar public avatar list (legacy)
 *   POST /api/session-token   → proxy LiveAvatar session token (legacy)
 *
 * Environment variables (put in Frontend/.env):
 *   LIVEKIT_API_KEY     — LiveKit API key
 *   LIVEKIT_API_SECRET  — LiveKit API secret
 *   LIVEKIT_URL         — wss://your-project.livekit.cloud
 *   PORT                — defaults to 3001
 */

import http from 'http';
import https from 'https';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

// Load .env if present
const __filename = fileURLToPath(import.meta.url);
const __dirname  = path.dirname(__filename);

try {
  const envPath = path.join(__dirname, '.env');
  const raw     = fs.readFileSync(envPath, 'utf8');
  raw.split('\n').forEach(line => {
    const m = line.match(/^\s*([^#=\s][^=]*?)\s*=\s*(.*?)\s*$/);
    if (m) process.env[m[1]] = m[2].replace(/^["']|["']$/g, '');
  });
} catch { /* no .env — that's fine */ }

const PORT               = parseInt(process.env.PORT  || '3001', 10);
const LIVEKIT_API_KEY    = process.env.LIVEKIT_API_KEY    || '';
const LIVEKIT_API_SECRET = process.env.LIVEKIT_API_SECRET || '';
const LIVEKIT_URL        = process.env.LIVEKIT_URL        || '';
const LIVEAVATAR_API_KEY = process.env.LIVEAVATAR_API_KEY || '';

/* ---------------------------------------------------------------
   Helpers
--------------------------------------------------------------- */
function sendJson(res, status, obj) {
  res.writeHead(status, {
    'Content-Type': 'application/json',
    'Access-Control-Allow-Origin': '*',
  });
  res.end(JSON.stringify(obj));
}

/* ---------------------------------------------------------------
   LiveKit Token  —  GET /api/livekit/token?room=…&participant=…
   
   Generates a short-lived participant JWT using the livekit-server-sdk.
   Uses dynamic import() to handle the ESM-only package.
--------------------------------------------------------------- */
async function handleLivekitToken(req, res) {
  if (!LIVEKIT_API_KEY || !LIVEKIT_API_SECRET || !LIVEKIT_URL) {
    sendJson(res, 503, {
      error: 'livekit_not_configured',
      message:
        'Set LIVEKIT_API_KEY, LIVEKIT_API_SECRET, and LIVEKIT_URL in Frontend/.env ' +
        'to enable the 3D avatar. See .env.example for the format. ' +
        'The interview still works with the fallback avatar.',
    });
    return;
  }

  const url          = new URL(req.url, `http://localhost:${PORT}`);
  const room         = url.searchParams.get('room')        || 'interview-room';
  const participant  = url.searchParams.get('participant') || 'candidate';

  try {
    const { AccessToken } = await import('livekit-server-sdk');

    const at = new AccessToken(LIVEKIT_API_KEY, LIVEKIT_API_SECRET, {
      identity: participant,
      ttl:      '30m',
    });

    at.addGrant({
      roomJoin:     true,
      room,
      canPublish:   true,    // candidate publishes audio
      canSubscribe: true,    // candidate subscribes to agent audio
    });

    const token = await at.toJwt();

    sendJson(res, 200, {
      token,
      serverUrl: LIVEKIT_URL,
      room,
      participant,
    });
  } catch (err) {
    console.error('[token] Error generating LiveKit token:', err.message);
    sendJson(res, 500, { error: 'token_generation_failed', message: err.message });
  }
}

/* ---------------------------------------------------------------
   Legacy: proxy LiveAvatar public avatar list
--------------------------------------------------------------- */
function proxyAvatarsList(res) {
  https
    .get('https://api.liveavatar.com/v1/avatars/public?page=1&page_size=20', (apiRes) => {
      let data = '';
      apiRes.on('data', chunk => (data += chunk));
      apiRes.on('end', () => {
        res.writeHead(apiRes.statusCode, {
          'Content-Type': 'application/json',
          'Access-Control-Allow-Origin': '*',
        });
        res.end(data);
      });
    })
    .on('error', err => sendJson(res, 502, { error: 'proxy_failed', message: err.message }));
}

/* ---------------------------------------------------------------
   Legacy: proxy LiveAvatar session token
--------------------------------------------------------------- */
function proxySessionToken(res) {
  if (!LIVEAVATAR_API_KEY) {
    sendJson(res, 500, {
      error:   'missing_api_key',
      message: 'Set LIVEAVATAR_API_KEY in Frontend/.env',
    });
    return;
  }

  const options = {
    hostname: 'api.liveavatar.com',
    path:     '/v1/sessions/token',
    method:   'POST',
    headers:  { 'X-API-KEY': LIVEAVATAR_API_KEY, 'Content-Type': 'application/json' },
  };

  const apiReq = https.request(options, apiRes => {
    let data = '';
    apiRes.on('data', chunk => (data += chunk));
    apiRes.on('end', () => {
      res.writeHead(apiRes.statusCode, {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',
      });
      res.end(data);
    });
  });
  apiReq.on('error', err => sendJson(res, 502, { error: 'proxy_failed', message: err.message }));
  apiReq.end();
}

/* ---------------------------------------------------------------
   HTTP Server
--------------------------------------------------------------- */
const server = http.createServer(async (req, res) => {
  // CORS pre-flight
  if (req.method === 'OPTIONS') {
    res.writeHead(204, {
      'Access-Control-Allow-Origin':  '*',
      'Access-Control-Allow-Methods': 'GET,POST,OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type',
    });
    res.end();
    return;
  }

  const { url, method } = req;

  if (url.startsWith('/api/livekit/token') && method === 'GET') {
    await handleLivekitToken(req, res);
    return;
  }

  if (url.startsWith('/api/avatars') && method === 'GET') {
    proxyAvatarsList(res);
    return;
  }

  if (url === '/api/session-token' && method === 'POST') {
    proxySessionToken(res);
    return;
  }

  // Health check
  if (url === '/api/health') {
    sendJson(res, 200, {
      status:    'ok',
      livekit:   !!(LIVEKIT_API_KEY && LIVEKIT_API_SECRET && LIVEKIT_URL),
      liveavatar: !!LIVEAVATAR_API_KEY,
    });
    return;
  }

  res.writeHead(404, { 'Content-Type': 'text/plain' });
  res.end('Not found');
});

server.listen(PORT, () => {
  console.log(`\n🟢 Mock Live API server → http://localhost:${PORT}`);
  console.log(`   LiveKit configured : ${!!(LIVEKIT_API_KEY && LIVEKIT_API_SECRET && LIVEKIT_URL) ? '✅ yes' : '⚠️  no — add to .env for 3D avatar'}`);
  console.log(`   LiveAvatar key     : ${LIVEAVATAR_API_KEY ? '✅ set' : '⚠️  not set'}`);
  console.log(`\n   Token endpoint     : GET /api/livekit/token?room=…&participant=…`);
  console.log(`   Vite should run on : http://localhost:5173\n`);
});