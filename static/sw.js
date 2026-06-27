/**
 * APEX Trading Bot PWA - Service Worker
 * Version: 4.0
 * 
 * Strategies:
 * - Cache-first for static assets (HTML, CSS, JS, manifest, icons)
 * - Network-first for API calls (/api/*)
 * - Stale-while-revalidate for the main page
 * - Offline fallback page
 */

const CACHE_NAME = 'apex-pwa-v4.0';
const PRECACHE_URLS = [
  '/',
  '/static/manifest.json',
  '/static/sw.js'
];

// Offline fallback page content
const OFFLINE_HTML = `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>APEX Trading Bot - Offline</title>
  <style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body {
      background: #0a0e17;
      color: #e0e0e0;
      font-family: 'Segoe UI', system-ui, sans-serif;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      min-height: 100vh;
      text-align: center;
      padding: 20px;
    }
    .offline-icon {
      font-size: 64px;
      margin-bottom: 20px;
      animation: pulse 2s ease-in-out infinite;
    }
    @keyframes pulse {
      0%, 100% { opacity: 0.6; }
      50% { opacity: 1; }
    }
    h1 {
      color: #ff6b35;
      font-size: 1.8rem;
      margin-bottom: 10px;
    }
    p {
      color: #8892a4;
      font-size: 1rem;
      max-width: 400px;
      line-height: 1.6;
      margin-bottom: 20px;
    }
    .retry-btn {
      background: linear-gradient(135deg, #ff6b35, #f7931e);
      color: #fff;
      border: none;
      padding: 12px 32px;
      border-radius: 8px;
      font-size: 1rem;
      font-weight: 600;
      cursor: pointer;
      transition: transform 0.2s, box-shadow 0.2s;
    }
    .retry-btn:hover {
      transform: translateY(-2px);
      box-shadow: 0 4px 20px rgba(255, 107, 53, 0.4);
    }
    .cached-info {
      margin-top: 24px;
      padding: 12px 20px;
      background: rgba(255,255,255,0.05);
      border-radius: 8px;
      border: 1px solid rgba(255,255,255,0.1);
      font-size: 0.85rem;
      color: #6b7a94;
    }
  </style>
</head>
<body>
  <div class="offline-icon">📡</div>
  <h1>Connection Lost</h1>
  <p>Market data is temporarily unavailable. You're viewing offline mode. Cached data may be displayed if available.</p>
  <button class="retry-btn" onclick="window.location.reload()">Retry Connection</button>
  <div class="cached-info">APEX Trading Bot v4.0 • Offline Mode</div>
</body>
</html>`;

// ==================== INSTALL EVENT ====================
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => {
        console.log('[SW] Precaching essential assets');
        return cache.addAll(PRECACHE_URLS);
      })
      .then(() => {
        console.log('[SW] Install complete, precached', PRECACHE_URLS.length, 'assets');
        return self.skipWaiting();
      })
      .catch((err) => {
        console.error('[SW] Precache failed:', err);
      })
  );
});

// ==================== ACTIVATE EVENT ====================
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((cacheNames) => {
        return Promise.all(
          cacheNames
            .filter((name) => name !== CACHE_NAME)
            .map((name) => {
              console.log('[SW] Deleting old cache:', name);
              return caches.delete(name);
            })
        );
      })
      .then(() => {
        console.log('[SW] Activated, cleaned old caches');
        return self.clients.claim();
      })
  );
});

// ==================== MESSAGE HANDLER ====================
self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SKIP_WAITING') {
    console.log('[SW] Received SKIP_WAITING message');
    self.skipWaiting();
  }
});

// ==================== FETCH EVENT ====================
self.addEventListener('fetch', (event) => {
  const { request } = event;
  const url = new URL(request.url);

  // Skip non-GET requests
  if (request.method !== 'GET') {
    return;
  }

  // Skip WebSocket and chrome-extension requests
  if (url.protocol === 'ws:' || url.protocol === 'wss:' || url.protocol === 'chrome-extension:') {
    return;
  }

  // API calls: Network-first strategy
  if (url.pathname.startsWith('/api/')) {
    event.respondWith(networkFirst(request));
    return;
  }

  // Static assets: Cache-first strategy
  if (isStaticAsset(url.pathname)) {
    event.respondWith(cacheFirst(request));
    return;
  }

  // Main page (root or HTML pages): Stale-while-revalidate
  if (isMainPage(url.pathname)) {
    event.respondWith(staleWhileRevalidate(request));
    return;
  }

  // Default: Cache-first with network fallback
  event.respondWith(cacheFirst(request));
});

// ==================== STRATEGY FUNCTIONS ====================

/**
 * Network-first strategy for API calls
 * Tries network first, falls back to cache, then returns error JSON
 */
async function networkFirst(request) {
  try {
    const networkResponse = await fetch(request);
    if (networkResponse.ok) {
      // Cache the successful response for offline fallback
      const cache = await caches.open(CACHE_NAME);
      cache.put(request, networkResponse.clone());
      return networkResponse;
    }
    // If network response is not ok, try cache
    const cachedResponse = await caches.match(request);
    if (cachedResponse) {
      console.log('[SW] Network failed, serving cached API response for', request.url);
      return cachedResponse;
    }
    // Both failed - return error JSON
    return new Response(
      JSON.stringify({
        success: false,
        error: 'offline',
        message: 'Market data unavailable - offline mode'
      }),
      {
        status: 503,
        statusText: 'Service Unavailable',
        headers: { 'Content-Type': 'application/json' }
      }
    );
  } catch (error) {
    // Network failed (offline), try cache
    const cachedResponse = await caches.match(request);
    if (cachedResponse) {
      console.log('[SW] Network error, serving cached API response for', request.url);
      return cachedResponse;
    }
    // Both failed - return error JSON
    console.log('[SW] API offline, no cache available for', request.url);
    return new Response(
      JSON.stringify({
        success: false,
        error: 'offline',
        message: 'Market data unavailable - offline mode'
      }),
      {
        status: 503,
        statusText: 'Service Unavailable',
        headers: { 'Content-Type': 'application/json' }
      }
    );
  }
}

/**
 * Cache-first strategy for static assets
 * Serves from cache, falls back to network, then offline page for HTML
 */
async function cacheFirst(request) {
  const cachedResponse = await caches.match(request);
  if (cachedResponse) {
    return cachedResponse;
  }

  try {
    const networkResponse = await fetch(request);
    if (networkResponse.ok) {
      const cache = await caches.open(CACHE_NAME);
      cache.put(request, networkResponse.clone());
    }
    return networkResponse;
  } catch (error) {
    // If it's a navigation request, return offline page
    if (request.mode === 'navigate') {
      return new Response(OFFLINE_HTML, {
        status: 200,
        headers: { 'Content-Type': 'text/html' }
      });
    }
    // For other assets, return a basic error
    throw error;
  }
}

/**
 * Stale-while-revalidate strategy for the main page
 * Serves cached version immediately, then updates cache in background
 */
async function staleWhileRevalidate(request) {
  const cache = await caches.open(CACHE_NAME);
  const cachedResponse = await cache.match(request);

  const networkPromise = fetch(request)
    .then((networkResponse) => {
      if (networkResponse.ok) {
        cache.put(request, networkResponse.clone());
      }
      return networkResponse;
    })
    .catch((error) => {
      console.log('[SW] SWR network fetch failed for', request.url);
      return cachedResponse;
    });

  // Return cached response immediately (or network if no cache)
  return cachedResponse || networkPromise;
}

// ==================== HELPER FUNCTIONS ====================

/**
 * Check if the request is a static asset
 */
function isStaticAsset(pathname) {
  return (
    pathname.startsWith('/static/') ||
    pathname.endsWith('.css') ||
    pathname.endsWith('.js') ||
    pathname.endsWith('.png') ||
    pathname.endsWith('.jpg') ||
    pathname.endsWith('.jpeg') ||
    pathname.endsWith('.svg') ||
    pathname.endsWith('.ico') ||
    pathname.endsWith('.woff') ||
    pathname.endsWith('.woff2') ||
    pathname.endsWith('.ttf') ||
    pathname.endsWith('.eot') ||
    pathname.endsWith('.json') // includes manifest.json
  );
}

/**
 * Check if the request is the main page
 */
function isMainPage(pathname) {
  return (
    pathname === '/' ||
    pathname === '/index.html' ||
    pathname.endsWith('.html')
  );
}
