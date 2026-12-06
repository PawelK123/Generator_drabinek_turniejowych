import { Badge, Paper, Text } from '@mantine/core'
import { useMatchOdds } from '../hooks/useMatches.ts'
import type { Match } from '../types/api.ts'
import { PlayerName } from './PlayerName.tsx'
import { formatOdds } from '../utils/format.ts'

interface Props {
  match: Match
  names: Map<number, string> // id zawodnika -> "Imię Nazwisko"
  clubs?: Map<number, string | null> // id zawodnika -> klub (pokazywany drobnym drukiem przy nazwisku)
  seeds?: Map<number, number | null> // id zawodnika -> numer rozstawienia (pokazywany na biało w nawiasie)
  waitingLabel?: string // opis pustego miejsca (domyślnie: czeka na zwycięzcę poprzedniej rundy)
  onSelect?: (match: Match) => void // kliknięcie otwiera wpisywanie wyniku
}

// Mecz w drabince albo w grupie: dwie linie (zawodnik i wygrane sety), pod spodem wyniki setów.
export function MatchCard({ match, names, clubs, seeds, waitingLabel = 'Czeka na zwycięzcę', onSelect }: Props) {
  const finished = match.status === 'finished'
  // wynik da się wpisać tylko, gdy znani są obaj zawodnicy (wolny los i puste miejsca odpadają)
  const playable = match.player1_id !== null && match.player2_id !== null && match.result_type !== 'bye'
  const clickable = onSelect !== undefined && playable
  // kursy tylko dla meczów, które jeszcze się nie odbyły (przy zbyt małej historii model ich nie poda)
  const odds = useMatchOdds(match.id, playable && !finished).data
  // po rozegraniu meczu kursy znikają, także te, które zostały jeszcze w pamięci podręcznej
  const showOdds = !finished && odds?.available === true

  // Jak w tenisie: nazwisko, wygrane sety, a obok małe punkty z kolejnych setów (po jednej kolumnie na set).
  function playerLine(side: 1 | 2) {
    const playerId = side === 1 ? match.player1_id : match.player2_id
    const sets = side === 1 ? match.p1_sets : match.p2_sets
    const isWinner = finished && playerId !== null && match.winner_id === playerId
    let label: string
    if (playerId !== null) label = names.get(playerId) ?? `Zawodnik ${playerId}`
    else label = match.result_type === 'bye' ? 'Wolny los' : waitingLabel

    return (
      <div className="match-line">
        {playerId !== null ? (
          <PlayerName
            name={label}
            club={clubs?.get(playerId)}
            seed={seeds?.get(playerId)}
            bold={isWinner}
            // zwycięzca limonkowy, przegrany przygaszony; wolny los i mecze bez wyniku na biało
            color={isWinner ? (match.result_type === 'bye' ? '#d6d6d6' : 'var(--accent)') : finished ? 'var(--mantine-color-dimmed)' : '#d6d6d6'}
          />
        ) : (
          <Text truncate style={{ flex: 1, minWidth: 0 }} c="dimmed" fs="italic">
            {label}
          </Text>
        )}
        <Text fw={isWinner ? 700 : 400} c={isWinner ? 'var(--accent)' : 'dimmed'} className="match-score">
          {sets ?? ''}
        </Text>
        {showOdds && (
          <Text size="sm" fw={700} className="match-odds">
            {formatOdds((side === 1 ? odds?.odds_p1 : odds?.odds_p2) ?? 0)}
          </Text>
        )}
        {match.sets.map((set) => {
          const mine = side === 1 ? set.p1_points : set.p2_points
          const theirs = side === 1 ? set.p2_points : set.p1_points
          return (
            <Text
              key={set.set_number}
              className="match-set-points"
              fw={mine > theirs ? 700 : 400}
              c={mine > theirs ? undefined : 'dimmed'}
            >
              {mine}
            </Text>
          )
        })}
      </div>
    )
  }

  const content = (
    <>
      {playerLine(1)}
      {playerLine(2)}
      {match.result_type === 'walkover' && (
        <Text size="xs" c="dimmed" mt={4}>
          <Badge variant="light" color="gray" size="xs">
            walkower
          </Badge>
        </Text>
      )}
      {clickable && !finished && (
        <span className="match-cta">Wpisz wynik</span>
      )}
    </>
  )

  if (clickable) {
    return (
      <Paper
        component="button"
        type="button"
        p="sm"
        radius="lg"
        bg="var(--surface)"
        className="match-card match-card-button"
        onClick={() => onSelect(match)}
        aria-label={finished ? 'Popraw wynik meczu' : 'Wpisz wynik meczu'}
      >
        {content}
      </Paper>
    )
  }

  return (
    <Paper p="sm" radius="lg" bg="var(--surface)" className="match-card">
      {content}
    </Paper>
  )
}
