const CACHE = 'radiozachet-v6';
const CORE = [
  '/theory/connections.svg',
  '/theory/dipole.svg',
  '/theory/discharge.svg',
  '/theory/filters.svg',
  '/theory/fm-bandwidth.svg',
  '/theory/image-channel.svg',
  '/theory/pll.svg',
  '/theory/propagation.svg',
  '/theory/receiver.svg',
  '/theory/resonance.svg',
  '/theory/rms.svg',
  '/theory/sampling.svg',
  '/theory/sidebands.svg',
  '/theory/swr.svg',
  '/theory/transmitters.svg',
  '/theory/two-tone.svg',
  '/theory/waves.svg',
  '/manifest.webmanifest',
  '/favicon.svg',
  '/icon-192.png',
  '/icon-512.png',
  '/icon-maskable-512.png',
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
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    await cache.addAll(CORE);
    const appShell = await fetch('/', { cache: 'no-store' });
    if (appShell.ok) await cache.put('/', appShell);
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((key) => key.startsWith('radiozachet-') && key !== CACHE).map((key) => caches.delete(key))))
      .then(() => self.clients.claim())
      .then(() => self.clients.matchAll({ type: 'window' }))
      .then((clients) => Promise.allSettled(clients.map((client) => client.navigate(client.url)))),
  );
});

self.addEventListener('fetch', (event) => {
  const request = event.request;
  if (request.method !== 'GET' || new URL(request.url).origin !== self.location.origin) return;

  if (request.mode === 'navigate') {
    event.respondWith((async () => {
      try {
        const response = await fetch(request, { cache: 'no-store' });
        if (response.ok) {
          const cache = await caches.open(CACHE);
          await cache.put('/', response.clone());
        }
        return response;
      } catch {
        return (await caches.match('/')) || Response.error();
      }
    })());
    return;
  }

  event.respondWith(
    caches.match(request).then((cached) => cached || fetch(request).then((response) => {
      if (response.ok) caches.open(CACHE).then((cache) => cache.put(request, response.clone()));
      return response;
    })),
  );
});
