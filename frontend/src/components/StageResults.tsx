import { Alert, Skeleton, Stack, Text } from '@mantine/core'
import { useState } from 'react'
import { useGroups, useMatches, useStandings } from '../hooks/useMatches.ts'
import type { Match, Stage } from '../types/api.ts'
import { describeStage } from '../utils/format.ts'
import { BracketView } from './BracketView.tsx'
import { GroupsView } from './GroupsView.tsx'
import { ResultModal } from './ResultModal.tsx'

interface Props {
  tournamentId: number
  stages: Stage[]
  names: Map<number, string>
  clubs: Map<number, string | null>
  seeds: Map<number, number | null>
}

// Widok turnieju po starcie: dla każdego etapu drabinka (pucharowy) albo grupy z tabelami (grupowy).
export function StageResults({ tournamentId, stages, names, clubs, seeds }: Props) {
  const matches = useMatches(tournamentId, true)
  const groups = useGroups(tournamentId, true)
  const standings = useStandings(tournamentId, true)

  const [selectedId, setSelectedId] = useState<number | null>(null)

  const failure = matches.error ?? groups.error ?? standings.error
  if (failure) {
    return (
      <Alert color="red" title="Nie udało się wczytać meczów">
        {failure.message}
      </Alert>
    )
  }
  if (!matches.data || !groups.data || !standings.data) return <Skeleton height={240} radius="xl" />

  // wybrany mecz bierzemy ze świeżej listy, więc okno zawsze pokazuje aktualny stan
  const selected = matches.data.find((m) => m.id === selectedId) ?? null
  const selectedStage = stages.find((st) => st.id === selected?.stage_id)
  const select = (match: Match) => setSelectedId(match.id)

  const ordered = [...stages].sort((a, b) => a.position - b.position)

  return (
    <Stack gap="xl">
      {ordered.map((stage) => {
        const stageMatches = matches.data.filter((m) => m.stage_id === stage.id)
        return (
          <Stack key={stage.id} gap="sm">
            {ordered.length > 1 && (
              <Text fz="1.5rem" ff="var(--font-display)">
                Etap {stage.position + 1}: {describeStage(stage)}
              </Text>
            )}
            {stage.type === 'knockout' ? (
              stageMatches.length === 0 ? (
                <Text c="dimmed">Mecze pojawią się po zakończeniu poprzedniego etapu.</Text>
              ) : (
                <BracketView matches={stageMatches} names={names} clubs={clubs} seeds={seeds} onSelectMatch={select} />
              )
            ) : stage.type === 'round_robin' ? (
              <GroupsView
                groups={groups.data.filter((g) => g.stage_id === stage.id)}
                standings={standings.data.filter((s) => s.stage_id === stage.id)}
                matches={stageMatches}
                names={names}
                clubs={clubs}
                seeds={seeds}
                onSelectMatch={select}
              />
            ) : (
              <Text c="dimmed">System szwajcarski nie jest jeszcze obsługiwany.</Text>
            )}
          </Stack>
        )
      })}
      <ResultModal
        tournamentId={tournamentId}
        match={selectedStage?.sets_to_win ? selected : null}
        setsToWin={selectedStage?.sets_to_win ?? 0}
        names={names}
        onClose={() => setSelectedId(null)}
      />
    </Stack>
  )
}
