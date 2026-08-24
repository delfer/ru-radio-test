const CACHE = 'radiozachet-v2';
const CORE = [
  '/',
  '/manifest.webmanifest',
  '/favicon.svg',
  '/icon-192.png',
  '/icon-512.png',
  '/og.png',
  '/questions/cept-prefix-hint.png',
  '/questions/harec-belgium-license-hint.png',
  '/questions/signal-waveforms.png',
  '/questions/signal-spectra.png',
  '/questions/fm-spectrum.png',
  '/questions/phase-spectrum.png',
  '/questions/fm-transmitter-blocks.png',
  '/questions/superheterodyne-blocks.png',
  '/questions/series-batteries.png',
  '/questions/filter-topologies.png',
  '/questions/rectifier-circuits.png',
  '/questions/smoothing-circuits.png',
  '/questions/detector-circuits.png',
  '/questions/receiver-conversions.png',
  '/questions/receiver-demodulation.png',
  '/questions/cw-ssb-transmitters.png',
  '/questions/fm-pll-transmitters.png',
  '/questions/two-tone-test-setup.png',
  '/questions/two-tone-oscillograms.png',
];

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(CORE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((key) => key !== CACHE).map((key) => caches.delete(key))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener('fetch', (event) => {
  const request = event.request;
  if (request.method !== 'GET' || new URL(request.url).origin !== self.location.origin) return;
  event.respondWith(
    caches.match(request).then((cached) => cached || fetch(request).then((response) => {
      if (response.ok) caches.open(CACHE).then((cache) => cache.put(request, response.clone()));
      return response;
    }).catch(() => caches.match('/'))),
  );
});
