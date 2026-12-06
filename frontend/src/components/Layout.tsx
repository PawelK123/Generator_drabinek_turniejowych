import { Container } from '@mantine/core'
import { NavLink, Outlet } from 'react-router-dom'
import { ConnectionStatus } from './ConnectionStatus.tsx'
import { Logo } from './Logo.tsx'

const LINKS = [
  { to: '/players', label: 'Zawodnicy' },
  { to: '/tournaments', label: 'Turnieje' },
]

// Układ całej aplikacji: u góry logo i tytuł, pod nimi pasek z opcjami, niżej treść strony.
export function Layout() {
  return (
    <>
      <header className="app-header">
        <Container size="lg">
          <div className="app-brand">
            <Logo size={44} />
            <span className="app-title">
              Generator <span className="accent-word">drabinek</span> turniejowych
            </span>
            <ConnectionStatus />
          </div>
          <nav className="app-nav" aria-label="Główne menu">
            {LINKS.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                className={({ isActive }) => (isActive ? 'nav-link nav-link-active' : 'nav-link')}
              >
                {link.label}
              </NavLink>
            ))}
          </nav>
        </Container>
      </header>
      <Container size="lg" py="xl" component="main">
        <Outlet />
      </Container>
    </>
  )
}
