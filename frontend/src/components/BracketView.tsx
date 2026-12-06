import { Text } from '@mantine/core'
import type { Match } from '../types/api.ts'
import { MatchCard } from './MatchCard.tsx'

interface Props {
  matches: Match[] // mecze jednego etapu pucharowego
  names: Map<number, string>
  clubs?: Map<number, string | null>
  seeds?: Map<number, number | null>
  onSelectMatch?: (match: Match) => void
}

// Nazwa rundy liczona od końca: finał, półfinał, ćwierćfinał, dalej "Runda N".
function roundTitle(round: number, lastRound: number): string {
  const fromEnd = lastRound - round
  if (fromEnd === 0) return 'Finał'
  if (fromEnd === 1) return 'Półfinał'
  if (fromEnd === 2) return 'Ćwierćfinał'
  return `Runda ${round}`
}

// Drabinka: kolumny to rundy. Na telefonie przewija się w poziomie, kolumna zatrzaskuje się przy brzegu.
export function BracketView({ matches, names, clubs, seeds, onSelectMatch }: Props) {
  if (matches.length === 0) return <Text c="dimmed">Brak meczów.</Text>

  const lastRound = Math.max(...matches.map((m) => m.round))
  // ostatnia runda: pozycja 0 to finał, pozycja 1 to mecz o 3. miejsce (pokazujemy go osobno, z boku)
  const thirdPlace = matches.find((m) => m.round === lastRound && m.position === 1)
  const mainMatches = matches.filter((m) => m !== thirdPlace)
  const rounds = [...new Set(mainMatches.map((m) => m.round))].sort((a, b) => a - b)

  const heading = (text: string) => (
    <Text fz="sm" c="dimmed" tt="uppercase" fw={600} mb="xs" style={{ letterSpacing: '0.04em' }}>
      {text}
    </Text>
  )

  return (
    <div className="bracket" role="group" aria-label="Drabinka turnieju">
      {rounds.map((round) => (
        <div key={round} className="bracket-round">
          {heading(roundTitle(round, lastRound))}
          <div className="bracket-matches">
            {mainMatches
              .filter((m) => m.round === round)
              .sort((a, b) => a.position - b.position)
              .map((m) => (
                <MatchCard key={m.id} match={m} names={names} clubs={clubs} seeds={seeds} onSelect={onSelectMatch} />
              ))}
          </div>
        </div>
      ))}
      {thirdPlace && (
        <div className="bracket-round bracket-side">
          {/* napis stoi tuż nad kafelkiem, który leży na dole kolumny */}
          <div className="bracket-matches">
            <div>
              {heading('Mecz o 3. miejsce')}
              <MatchCard
                match={thirdPlace}
                names={names}
                clubs={clubs}
                seeds={seeds}
                onSelect={onSelectMatch}
                waitingLabel="Czeka na przegranego"
              />
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
