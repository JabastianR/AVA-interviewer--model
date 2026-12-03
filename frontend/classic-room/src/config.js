/**
 * Application Configuration — resolves Backend HTTP and WebSocket endpoints.
 *  1. Docker build (VITE_SAME_ORIGIN=true): everything goes through the nginx gateway on the SAME origin.
 *  2. Explicit override: VITE_BACKEND_URL / VITE_WS_URL.
 *  3. Plain `npm run dev`: backend on <this host>:9001.
 */
const getHost = () => (typeof window !== 'undefined' && window.location ? window.location.hostname || 'localhost' : 'localhost');
const getHttpProtocol = () => (typeof window !== 'undefined' && window.location ? window.location.protocol : 'http:');
const getWsProtocol = () => (getHttpProtocol() === 'https:' ? 'wss:' : 'ws:');

export const BACKEND_PORT = 9001;
const SAME_ORIGIN = import.meta.env.VITE_SAME_ORIGIN === 'true';
const origin = typeof window !== 'undefined' ? window.location.origin : 'http://localhost';
const hostWithPort = typeof window !== 'undefined' ? window.location.host : 'localhost';

export const API_BASE_URL =
  import.meta.env.VITE_BACKEND_URL ||
  (SAME_ORIGIN ? origin : `${getHttpProtocol()}//${getHost()}:${BACKEND_PORT}`);

export const WS_BASE_URL =
  import.meta.env.VITE_WS_URL ||
  (SAME_ORIGIN ? `${getWsProtocol()}//${hostWithPort}` : `${getWsProtocol()}//${getHost()}:${BACKEND_PORT}`);
