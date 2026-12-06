import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { MantineProvider } from '@mantine/core'
import { Notifications } from '@mantine/notifications'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter } from 'react-router-dom'
import '@fontsource-variable/inter/wght.css' // czcionka interfejsu (obsługuje polskie znaki)
import '@fontsource/instrument-serif/400.css' // czcionka nagłówków
import '@fontsource/instrument-serif/400-italic.css'
import '@mantine/core/styles.css'
import '@mantine/notifications/styles.css'
import './index.css' // po stylach Mantine, żeby nasze kolory miały pierwszeństwo
import App from './App.tsx'
import { theme } from './theme.ts'

const queryClient = new QueryClient()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <MantineProvider theme={theme} defaultColorScheme="dark">
        <Notifications position="top-right" />
        <BrowserRouter>
          <App />
        </BrowserRouter>
      </MantineProvider>
    </QueryClientProvider>
  </StrictMode>,
)
