// Guarda só a interface, para o app abrir rápido e sem tela branca quando o Mac não responde.
// Dados da carteira (/api) nunca ficam em cache: sempre vêm do servidor.
const CACHE = 'carteira-interface-v1'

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
    // Rede primeiro: uma versão nova da interface vale assim que o servidor responde.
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
    // O nome tem hash: o conteúdo nunca muda.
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
