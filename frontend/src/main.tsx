import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import { Navegacao } from './componentes/Navegacao'
import './design/tokens.css'
import { ProvedorMoeda } from './lib/moeda'
import { Ajustes } from './telas/Ajustes'
import { Aporte } from './telas/Aporte'
import { Carteira } from './telas/Carteira'
import { Metas } from './telas/Metas'
import { VisaoGeral } from './telas/VisaoGeral'

// Só no build servido pelo FastAPI: no `npm run dev`, o cache atrapalharia.
if (import.meta.env.PROD && 'serviceWorker' in navigator) {
  void navigator.serviceWorker.register('/sw.js').catch(() => {
    // Sem service worker o app funciona igual, só não abre sem servidor.
  })
}

const clienteConsultas = new QueryClient({
  // O servidor é local: "estar offline" não impede a consulta.
  defaultOptions: { queries: { retry: 1, networkMode: 'always' } },
})

createRoot(document.getElementById('raiz')!).render(
  <StrictMode>
    <QueryClientProvider client={clienteConsultas}>
      <ProvedorMoeda>
      <BrowserRouter>
        <Navegacao />
        <div className="md:pl-60">
          <Routes>
            <Route path="/" element={<VisaoGeral />} />
            <Route path="/carteira" element={<Carteira />} />
            <Route path="/aporte" element={<Aporte />} />
            <Route path="/metas" element={<Metas />} />
            <Route path="/ajustes" element={<Ajustes />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </div>
      </BrowserRouter>
      </ProvedorMoeda>
    </QueryClientProvider>
  </StrictMode>,
)
