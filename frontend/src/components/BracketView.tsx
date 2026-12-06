import { Text } from '@mantine/core'
import type { Match } from '../types/api.ts'
import { MatchCard } from './MatchCard.tsx'

interface Props {
  matches: Match[] // mecze jednego etapu pucharowego
  names: Map<number, string>
  clubs?: Map<number, string | null>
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
export function BracketView({ matches, names, clubs, onSelectMatch }: Props) {
  if (matches.length === 0) return <Text c="dimmed">Brak meczów.</Text>

  const rounds = [...new Set(matches.map((m) => m.round))].sort((a, b) => a - b)
  const lastRound = rounds[rounds.length - 1]

  return (
    <div className="bracket" role="group" aria-label="Drabinka turnieju">
      {rounds.map((round) => (
        <div key={round} className="bracket-round">
          <Text fz="sm" c="dimmed" tt="uppercase" fw={600} mb="xs" style={{ letterSpacing: '0.04em' }}>
            {roundTitle(round, lastRound)}
          </Text>
          <div className="bracket-matches">
            {matches
              .filter((m) => m.round === round)
              .sort((a, b) => a.position - b.position)
              .map((m) => (
                <MatchCard key={m.id} match={m} names={names} clubs={clubs} onSelect={onSelectMatch} />
              ))}
          </div>
        </div>
      ))}
    </div>
  )
}
