import { Navigate, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout.tsx'
import { PlayersPage } from './pages/PlayersPage.tsx'
import { TournamentPage } from './pages/TournamentPage.tsx'
import { TournamentsPage } from './pages/TournamentsPage.tsx'

function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Navigate to="/players" replace />} />
        <Route path="players" element={<PlayersPage />} />
        <Route path="tournaments" element={<TournamentsPage />} />
        <Route path="tournaments/:id" element={<TournamentPage />} />
        <Route path="*" element={<Navigate to="/players" replace />} />
      </Route>
    </Routes>
  )
}

export default App
