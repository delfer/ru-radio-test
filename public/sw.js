const base = new URL(self.registration.scope).pathname;
const prefix = base === '/' ? 'radiozachet-v' : 'radiozachet:' + base + ':v';
const CACHE = prefix + 'v7-dev';
const CORE = [
  /* build assets */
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
].map(path => base + path.slice(1));

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    await cache.addAll([...CORE, base].map(url => new Request(url, { cache: 'reload' })));
    // Wait until the last old window closes before retiring its assets.
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter(key => key.startsWith(prefix) && key !== CACHE)
      .map(key => caches.delete(key)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (event) => {
  const { request } = event;
  const url = new URL(request.url);
  if (request.method !== 'GET' || url.origin !== self.location.origin) return;
  const home = request.mode === 'navigate' && url.pathname === base;
  if (!home && !CORE.includes(url.pathname)) return;
  event.respondWith((async () => {
    const cached = await caches.open(CACHE).then(cache => cache.match(home ? base : url.pathname))
      .catch(() => undefined);
    if (!home) return cached || fetch(request);
    try {
      const response = await fetch(request, { cache: 'no-store' });
      return response.ok || !cached ? response : cached;
    } catch (error) {
      if (cached) return cached;
      throw error;
    }
  })());
});
