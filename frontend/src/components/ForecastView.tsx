import { Alert, Paper, Skeleton, Stack, Text } from '@mantine/core'
import { useForecast } from '../hooks/useMatches.ts'
import { PlayerName } from './PlayerName.tsx'

interface Props {
  tournamentId: number
  names: Map<number, string>
  clubs: Map<number, string | null>
}

// Nagłówek kolumny: do czego zawodnik awansuje, gdy wygra mecz danej rundy (ostatnia kolumna to tytuł).
function reachLabel(index: number, rounds: number): string {
  const fromEnd = rounds - 1 - index
  if (fromEnd === 0) return 'Tytuł'
  if (fromEnd === 1) return 'Finał'
  if (fromEnd === 2) return 'Półfinał'
  if (fromEnd === 3) return 'Ćwierćfinał'
  return `Runda ${index + 2}`
}

function percent(value: number): string {
  if (value >= 0.9995) return '100%'
  if (value > 0 && value < 0.01) return '<1%'
  return `${Math.round(value * 100)}%`
}

// Prognoza turnieju pucharowego: dla każdego zawodnika szansa na awans do kolejnych rund i na wygranie turnieju.
export function ForecastView({ tournamentId, names, clubs }: Props) {
  const { data: forecast, isPending, error } = useForecast(tournamentId, true)

  if (error) {
    return (
      <Alert color="gray" title="Prognoza niedostępna">
        {error.message}
      </Alert>
    )
  }
  if (isPending || !forecast) return <Skeleton height={240} radius="xl" />

  const nameOf = (id: number) => names.get(id) ?? `Zawodnik ${id}`

  if (!forecast.available) {
    return (
      <Paper p="lg" radius="xl" className="glow-card">
        <Stack gap="xs">
          <Text fz="1.5rem" ff="var(--font-display)">
            Prognoza turnieju
          </Text>
          <Text>
            Za mało danych: każdy zawodnik musi mieć {forecast.matches_required} rozegranych meczów w poprzednich
            turniejach.
          </Text>
          {forecast.shortages.map((s) => (
            <Text key={s.player_id} c="dimmed" size="sm">
              {nameOf(s.player_id)}: {s.matches_used} z {forecast.matches_required}
            </Text>
          ))}
        </Stack>
      </Paper>
    )
  }

  const best = Math.max(...forecast.players.map((p) => p.title_probability), 0.0001)

  return (
    <Paper p="lg" radius="xl" className="glow-card">
      <Text fz="1.5rem" ff="var(--font-display)" mb={2}>
        Prognoza turnieju
      </Text>
      <Text c="dimmed" size="sm" mb="sm">
        Szanse liczone ze stanu sprzed turnieju (ranking Elo i forma z poprzednich turniejów), więc nie zmieniają
        się po wpisaniu wyników.
      </Text>
      <div className="final-table-wrap">
        <table className="final-table">
          <thead>
            <tr>
              <th>Zawodnik</th>
              {forecast.players[0]?.round_win_probabilities.slice(0, -1).map((_, index) => (
                <th key={index} className="forecast-chance">
                  {reachLabel(index, forecast.rounds)}
                </th>
              ))}
              <th className="forecast-title">Tytuł</th>
            </tr>
          </thead>
          <tbody>
            {forecast.players.map((player) => (
              <tr key={player.player_id}>
                <td>
                  <PlayerName name={nameOf(player.player_id)} club={clubs.get(player.player_id)} />
                </td>
                {player.round_win_probabilities.slice(0, -1).map((value, index) => (
                  <td key={index} className="forecast-chance">
                    {percent(value)}
                  </td>
                ))}
                <td className="forecast-title">
                  {percent(player.title_probability)}
                  <div className="forecast-bar" style={{ width: `${(player.title_probability / best) * 100}%`, marginLeft: 'auto' }} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Paper>
  )
}
