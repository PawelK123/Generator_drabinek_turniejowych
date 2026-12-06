import { Paper, Skeleton, Text } from '@mantine/core'
import { useFinalStandings } from '../hooks/useMatches.ts'
import type { FinalStandingRow } from '../types/api.ts'
import { EloValue } from './EloValue.tsx'

interface Props {
  tournamentId: number
  names: Map<number, string>
  clubs: Map<number, string | null>
}

// Etykieta miejsca: "3." albo zakres "5.-6." dla miejsca dzielonego (pokazywany tylko w pierwszym wierszu).
function placeLabel(row: FinalStandingRow, rows: FinalStandingRow[], index: number): string {
  const sharing = rows.filter((r) => r.rank === row.rank).length
  if (index > 0 && rows[index - 1].rank === row.rank) return ''
  return sharing > 1 ? `${row.rank}.\u2013${row.rank + sharing - 1}.` : `${row.rank}.`
}

// Klasyfikacja końcowa zakończonego turnieju w formie tabeli: miejsce, zawodnik, klub i Elo ze zmianą.
export function FinalStandings({ tournamentId, names, clubs }: Props) {
  const { data: rows, isPending, error } = useFinalStandings(tournamentId, true)

  if (error) return null // klasyfikacja jest dodatkiem, więc błąd nie psuje reszty strony
  if (isPending || !rows) return <Skeleton height={160} radius="xl" />

  const winners = rows.filter((r) => r.rank === 1)
  const nameOf = (id: number) => names.get(id) ?? `Zawodnik ${id}`

  return (
    <Paper p="lg" radius="xl" className="glow-card">
      <Text fz="1.5rem" ff="var(--font-display)" mb={winners.length === 1 ? 2 : 'sm'}>
        Klasyfikacja końcowa
      </Text>
      {winners.length === 1 && (
        <Text fz="1.1rem" mb="sm" c="var(--accent)" fw={600}>
          Zwycięzca: {nameOf(winners[0].player_id)}
        </Text>
      )}

      <div className="final-table-wrap">
        <table className="final-table">
          <thead>
            <tr>
              <th className="final-place">Miejsce</th>
              <th>Zawodnik</th>
              <th className="final-note">Wynik</th>
              <th className="final-elo">Elo</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row, index) => (
              <tr key={row.player_id}>
                <td className={row.rank === 1 ? 'final-place final-first' : 'final-place'}>
                  {placeLabel(row, rows, index)}
                </td>
                <td>
                  <div className={row.rank === 1 ? 'final-name final-first' : 'final-name'}>
                    {nameOf(row.player_id)}
                  </div>
                  {clubs.get(row.player_id) && <span className="club-tag">{clubs.get(row.player_id)}</span>}
                </td>
                <td className="final-note">{row.note}</td>
                <td className="final-elo">
                  {row.elo_after !== null ? <EloValue elo={row.elo_after} change={row.elo_change} /> : '\u2013'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Paper>
  )
}
