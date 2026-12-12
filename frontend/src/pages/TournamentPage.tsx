import { Alert, Badge, Button, Group, Modal, SimpleGrid, Skeleton, Stack, Tabs, Text, Title } from '@mantine/core'
import { notifications } from '@mantine/notifications'
import { useDisclosure } from '@mantine/hooks'
import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ApiError } from '../api/client.ts'
import { AvailablePlayers } from '../components/AvailablePlayers.tsx'
import { FinalStandings } from '../components/FinalStandings.tsx'
import { ForecastView } from '../components/ForecastView.tsx'
import { StageResults } from '../components/StageResults.tsx'
import { StartControls } from '../components/StartControls.tsx'
import { StartList } from '../components/StartList.tsx'
import { usePlayers } from '../hooks/usePlayers.ts'
import { useDeleteTournament, useEntryMutations, useStartTournament, useTournament } from '../hooks/useTournament.ts'
import type { SeedingMode } from '../types/api.ts'
import { describeStage, STATUS } from '../utils/format.ts'

function showError(error: unknown) {
  const message = error instanceof ApiError ? error.message : 'Operacja się nie udała'
  notifications.show({ title: 'Błąd', message, color: 'red' })
}

export function TournamentPage() {
  const { id } = useParams()
  const tournamentId = Number(id)
  const { data: tournament, isPending, error } = useTournament(tournamentId)
  const { data: players } = usePlayers('')
  const { add, remove } = useEntryMutations(tournamentId)
  const start = useStartTournament(tournamentId)
  const deleteDraft = useDeleteTournament(tournamentId)
  const navigate = useNavigate()
  const [deleting, deleteModal] = useDisclosure(false)
  const [mode, setMode] = useState<SeedingMode>('elo')
  const [manualIds, setManualIds] = useState<number[]>([])
  const [fullOpened, full] = useDisclosure(false)

  const back = (
    <Text component={Link} to="/tournaments" c="dimmed" size="sm" style={{ textDecoration: 'none' }}>
      ← Turnieje
    </Text>
  )

  if (error) {
    return (
      <Stack gap="lg">
        {back}
        <Alert color="red" title="Nie udało się wczytać turnieju">
          {error.message}
        </Alert>
      </Stack>
    )
  }
  if (isPending || !tournament) {
    return (
      <Stack gap="lg">
        {back}
        <Skeleton height={60} radius="lg" />
        <Skeleton height={200} radius="xl" />
      </Stack>
    )
  }

  const isDraft = tournament.status === 'draft'
  const playersById = new Map((players ?? []).map((p) => [p.id, p]))
  const names = new Map(tournament.entries.map((e) => [e.player.id, `${e.player.first_name} ${e.player.last_name}`]))
  const clubs = new Map(tournament.entries.map((e) => [e.player.id, e.player.club]))
  const seeds = new Map(tournament.entries.map((e) => [e.player.id, e.seed]))
  const entered = new Set(tournament.entries.map((e) => e.player.id))
  const available = (players ?? []).filter((p) => !entered.has(p.id))

  // ręczna kolejność: zapamiętane id (bez usuniętych) + nowo dodani na końcu, od najwyższego Elo
  const byElo = [...tournament.entries]
    .map((e) => e.player.id)
    .sort((a, b) => (playersById.get(b)?.elo ?? 0) - (playersById.get(a)?.elo ?? 0))
  const manualOrder = [
    ...manualIds.filter((pid) => entered.has(pid)),
    ...byElo.filter((pid) => !manualIds.includes(pid)),
  ]

  function move(playerId: number, direction: -1 | 1) {
    const order = [...manualOrder]
    const from = order.indexOf(playerId)
    const to = from + direction
    if (to < 0 || to >= order.length) return
    ;[order[from], order[to]] = [order[to], order[from]]
    setManualIds(order)
  }

  function deleteTournamentDraft() {
    deleteDraft.mutate(undefined, {
      onSuccess: () => {
        deleteModal.close()
        notifications.show({ title: 'Szkic usunięty', message: tournament?.name })
        navigate('/tournaments')
      },
      onError: showError,
    })
  }

  function startTournament() {
    start.mutate(
      { mode, order: manualOrder },
      {
        onSuccess: () => notifications.show({ title: 'Turniej rozpoczęty', message: tournament?.name }),
        onError: showError,
      },
    )
  }

  const renderList = (onOpenFull?: () => void) => (
    <StartList
      entries={tournament.entries}
      playersById={playersById}
      canEdit={isDraft}
      onRemove={(playerId) => remove.mutate(playerId, { onError: showError })}
      manualOrder={isDraft && mode === 'manual' ? manualOrder : undefined}
      onMove={move}
      onOpenFull={onOpenFull}
    />
  )

  const stageResults = (
    <StageResults tournamentId={tournamentId} stages={tournament.stages} names={names} clubs={clubs} seeds={seeds} />
  )

  return (
    <Stack gap="lg">
      {back}
      <Stack gap="xs" align="flex-start">
        <Badge variant="light" color={STATUS[tournament.status].color} size="sm">
          {STATUS[tournament.status].label}
        </Badge>
        <Title order={2} fz="clamp(2rem, 6vw, 3rem)">
          {tournament.name}
        </Title>
        {tournament.stages.map((stage) => (
          <Text key={stage.id} c="dimmed">
            {describeStage(stage)}
          </Text>
        ))}
        {isDraft && (
          <Button variant="light" color="red" size="compact-sm" onClick={deleteModal.open}>
            Usuń szkic
          </Button>
        )}
      </Stack>

      {isDraft ? (
        // komputer: lista startowa i rozstawienie po lewej, ranking po prawej; telefon: ranking u góry, niżej reszta
        <SimpleGrid cols={{ base: 1, md: 2 }} spacing="lg" style={{ alignItems: 'start' }}>
          <div className="pick-column">
            {renderList(full.open)}
            <StartControls
              mode={mode}
              onModeChange={setMode}
              playersCount={tournament.entries.length}
              tournamentName={tournament.name}
              stageLabels={tournament.stages.map(describeStage)}
              summaryRows={(mode === 'manual' ? manualOrder : byElo).map((pid) => {
                const entry = tournament.entries.find((e) => e.player.id === pid)
                const player = playersById.get(pid)
                return {
                  id: pid,
                  name: `${entry?.player.first_name ?? ''} ${entry?.player.last_name ?? ''}`.trim(),
                  club: entry?.player.club ?? null,
                  elo: player?.elo ?? 0,
                  eloChange: player?.elo_change ?? null,
                }
              })}
              starting={start.isPending}
              onStart={startTournament}
              onTooFew={() =>
                notifications.show({
                  title: 'Za mało zawodników',
                  message: 'Do rozpoczęcia turnieju potrzeba co najmniej 2 zawodników.',
                  color: 'red',
                })
              }
            />
          </div>
          <div className="pick-ranking">
            <AvailablePlayers players={available} onPick={(p) => add.mutate(p, { onError: showError })} />
          </div>
        </SimpleGrid>
      ) : (
        <>
          {tournament.status === 'finished' && (
            <FinalStandings tournamentId={tournamentId} names={names} clubs={clubs} />
          )}
          {/* prognoza jest na razie tylko dla systemu pucharowego (pierwszy etap = drabinka) */}
          {tournament.stages[0]?.type === 'knockout' ? (
            <Tabs defaultValue="bracket" variant="pills" keepMounted={false}>
              <Tabs.List mb="md">
                <Tabs.Tab value="bracket">Drabinka</Tabs.Tab>
                <Tabs.Tab value="forecast">Prognoza turnieju</Tabs.Tab>
              </Tabs.List>
              <Tabs.Panel value="bracket">{stageResults}</Tabs.Panel>
              <Tabs.Panel value="forecast">
                <ForecastView tournamentId={tournamentId} names={names} clubs={clubs} />
              </Tabs.Panel>
            </Tabs>
          ) : (
            stageResults
          )}
          {/* po zakończeniu turnieju lista startowa nie jest potrzebna: są wyniki, drabinka i klasyfikacja */}
          {tournament.status !== 'finished' && <div className="pick-column">{renderList(full.open)}</div>}
        </>
      )}
      <Modal opened={deleting} onClose={deleteModal.close} title="Usunąć szkic turnieju?" centered>
        <Stack gap="md">
          <Text>
            Turniej „{tournament.name}" zostanie usunięty razem z listą startową. Tej operacji nie można cofnąć.
          </Text>
          <Group justify="flex-end">
            <Button variant="subtle" color="gray" onClick={deleteModal.close}>
              Anuluj
            </Button>
            <Button color="red" loading={deleteDraft.isPending} onClick={deleteTournamentDraft}>
              Usuń
            </Button>
          </Group>
        </Stack>
      </Modal>
      <Modal opened={fullOpened} onClose={full.close} title="Lista startowa" fullScreen>
        <div style={{ maxWidth: 720, margin: '0 auto' }}>{renderList()}</div>
      </Modal>
    </Stack>
  )
}
