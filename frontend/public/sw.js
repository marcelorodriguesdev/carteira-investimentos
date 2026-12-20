// Caches only the interface, so the app opens fast and without a blank screen when the server is down.
// Portfolio data (/api) is never cached: it always comes from the server.
const CACHE = 'carteira-interface-v2'

self.addEventListener('install', (evento) => {
  evento.waitUntil(caches.open(CACHE).then((cache) => cache.add('/')))
  self.skipWaiting()
})

self.addEventListener('activate', (evento) => {
  evento.waitUntil(
    caches
      .keys()
      .then((nomes) => Promise.all(nomes.filter((n) => n !== CACHE).map((n) => caches.delete(n))))
      .then(() => self.clients.claim()),
  )
})

self.addEventListener('fetch', (evento) => {
  const { request } = evento
  const url = new URL(request.url)
  if (request.method !== 'GET' || url.origin !== location.origin || url.pathname.startsWith('/api')) return

  if (request.mode === 'navigate') {
    // Network first: a new interface version applies as soon as the server answers.
    evento.respondWith(
      fetch(request)
        .then((resposta) => {
          if (resposta.ok) {
            const copia = resposta.clone()
            caches.open(CACHE).then((cache) => cache.put('/', copia))
          }
          return resposta
        })
        .catch(() => caches.match('/')),
    )
    return
  }

  if (url.pathname.startsWith('/assets/')) {
    // The name has a hash: the content never changes.
    evento.respondWith(
      caches.match(request).then(
        (salva) =>
          salva ??
          fetch(request).then((resposta) => {
            if (resposta.ok) {
              const copia = resposta.clone()
              caches.open(CACHE).then((cache) => cache.put(request, copia))
            }
            return resposta
          }),
      ),
    )
  }
})
