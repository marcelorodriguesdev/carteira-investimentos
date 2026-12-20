import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import { EmBreve } from './componentes/EmBreve'
import { Navegacao } from './componentes/Navegacao'
import { Tela } from './componentes/Tela'
import './design/tokens.css'
import { Ajustes } from './telas/Ajustes'
import { VisaoGeral } from './telas/VisaoGeral'

const clienteConsultas = new QueryClient({
  // O servidor é local: "estar offline" não impede a consulta.
  defaultOptions: { queries: { retry: 1, networkMode: 'always' } },
})

createRoot(document.getElementById('raiz')!).render(
  <StrictMode>
    <QueryClientProvider client={clienteConsultas}>
      <BrowserRouter>
        <Navegacao />
        <div className="md:pl-60">
          <Routes>
            <Route path="/" element={<VisaoGeral />} />
            <Route
              path="/carteira"
              element={
                <Tela titulo="Carteira">
                  <EmBreve icone="carteira" titulo="Nenhum ativo por aqui" texto="O cadastro chega na Fase 2 e as cotações, na Fase 3." />
                </Tela>
              }
            />
            <Route
              path="/aporte"
              element={
                <Tela titulo="Aporte">
                  <EmBreve icone="aporte" titulo="Planeje seu próximo aporte" texto="A simulação chega na Fase 5." />
                </Tela>
              }
            />
            <Route
              path="/metas"
              element={
                <Tela titulo="Metas">
                  <EmBreve icone="metas" titulo="Defina a carteira ideal" texto="Os controles de meta chegam na Fase 2." />
                </Tela>
              }
            />
            <Route path="/ajustes" element={<Ajustes />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </div>
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
)
