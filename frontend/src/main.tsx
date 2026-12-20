import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import { Navigation } from './components/Navigation'
import './design/tokens.css'
import { CurrencyProvider } from './lib/currency'
import { Settings } from './screens/Settings'
import { Contribution } from './screens/Contribution'
import { Portfolio } from './screens/Portfolio'
import { Targets } from './screens/Targets'
import { Overview } from './screens/Overview'

// Only in the build served by FastAPI: under `npm run dev`, the cache would get in the way.
if (import.meta.env.PROD && 'serviceWorker' in navigator) {
  void navigator.serviceWorker.register('/sw.js').catch(() => {
    // Without a service worker the app works the same, it just cannot open without the server.
  })
}

const queryClient = new QueryClient({
  // The server is local: "being offline" does not block the query.
  defaultOptions: { queries: { retry: 1, networkMode: 'always' } },
})

createRoot(document.getElementById('raiz')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <CurrencyProvider>
      <BrowserRouter>
        <Navigation />
        <div className="md:pl-60">
          <Routes>
            <Route path="/" element={<Overview />} />
            <Route path="/portfolio" element={<Portfolio />} />
            <Route path="/contribution" element={<Contribution />} />
            <Route path="/targets" element={<Targets />} />
            <Route path="/settings" element={<Settings />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </div>
      </BrowserRouter>
      </CurrencyProvider>
    </QueryClientProvider>
  </StrictMode>,
)
