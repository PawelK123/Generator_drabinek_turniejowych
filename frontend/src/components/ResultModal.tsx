import { Alert, Button, Group, Modal, NumberInput, Paper, SegmentedControl, Stack, Text } from '@mantine/core'
import { notifications } from '@mantine/notifications'
import { useState } from 'react'
import { ApiError } from '../api/client.ts'
import { useEnterResult, useMatchOdds } from '../hooks/useMatches.ts'
import type { Match, ResultInput } from '../types/api.ts'
import { formatChance, formatOdds } from '../utils/format.ts'
import { analyzeRace, type ScoreField, type SetValues } from '../utils/scoring.ts'

interface Props {
  tournamentId: number
  match: Match | null // mecz, którego wynik wpisujemy; null = okno zamknięte
  setsToWin: number // mecz do N wygranych setów (z ustawień etapu)
  names: Map<number, string>
  onClose: () => void
}

// Wiersz tabeli wyników: etykieta seta, punkty zawodnika 1, dwukropek, punkty zawodnika 2.
const GRID = '4.5rem 1fr 0.75rem 1fr'

export function ResultModal({ tournamentId, match, setsToWin, names, onClose }: Props) {
  return (
    <Modal opened={match !== null} onClose={onClose} title="Wynik meczu" centered size="md">
      {/* formularz montowany od nowa dla każdego meczu, więc zawsze startuje z jego aktualnym wynikiem */}
      {match && (
        <ResultForm
          key={match.id}
          tournamentId={tournamentId}
          match={match}
          setsToWin={setsToWin}
          names={names}
          onClose={onClose}
        />
      )}
    </Modal>
  )
}

function ResultForm({ tournamentId, match, setsToWin, names, onClose }: Omit<Props, 'match'> & { match: Match }) {
  const maxSets = 2 * setsToWin - 1 // np. mecz do 3 setów trwa najwyżej 5 setów
  const player1 = names.get(match.player1_id ?? -1) ?? 'Zawodnik 1'
  const player2 = names.get(match.player2_id ?? -1) ?? 'Zawodnik 2'

  const [mode, setMode] = useState<'sets' | 'walkover'>(match.result_type === 'walkover' ? 'walkover' : 'sets')
  const [values, setValues] = useState<SetValues[]>(() =>
    Array.from({ length: maxSets }, (_, i) => ({
      p1: match.sets[i]?.p1_points ?? '',
      p2: match.sets[i]?.p2_points ?? '',
    })),
  )
  const [walkoverWinner, setWalkoverWinner] = useState<number | null>(
    match.result_type === 'walkover' ? match.winner_id : null,
  )
  const [serverError, setServerError] = useState<string | null>(null)
  const save = useEnterResult(tournamentId)

  const oddsData = useMatchOdds(match.id, match.status !== 'finished').data
  const odds = match.status === 'finished' ? undefined : oddsData
  const race = analyzeRace(values, setsToWin)
  const canSave = mode === 'sets' ? race.valid : walkoverWinner !== null

  function setField(index: number, field: 'p1' | 'p2', value: string | number) {
    const next: ScoreField = value === '' ? '' : Number(value)
    setValues((current) => current.map((row, i) => (i === index ? { ...row, [field]: next } : row)))
    setServerError(null)
  }

  function submit() {
    const result: ResultInput =
      mode === 'sets' ? { sets: race.sets } : { walkover_winner_id: walkoverWinner as number }
    save.mutate(
      { matchId: match.id, result },
      {
        onSuccess: () => {
          notifications.show({ title: 'Wynik zapisany', message: `${player1} – ${player2}` })
          onClose()
        },
        onError: (error) => setServerError(error instanceof ApiError ? error.message : 'Nie udało się zapisać wyniku'),
      },
    )
  }

  const winnerName = race.winner === 1 ? player1 : race.winner === 2 ? player2 : null

  return (
    <Stack gap="md">
      <Text c="dimmed" size="sm">
        Mecz do {setsToWin} wygranych setów (najwyżej {maxSets} sety).
      </Text>

      {odds && (
        <Paper p="sm" radius="lg" bg="var(--surface)" withBorder>
          <Text size="xs" c="dimmed" mb={4}>
            Kursy (model, marża {Math.round(odds.margin * 100)}%)
          </Text>
          {odds.available && odds.odds_p1 && odds.odds_p2 ? (
            <Group justify="space-between" wrap="nowrap">
              <Text fw={600}>
                {player1}: <span className="odds-badge">{formatOdds(odds.odds_p1)}</span>{' '}
                <Text span size="xs" c="dimmed">
                  ({formatChance(odds.p1_win_probability ?? 0)})
                </Text>
              </Text>
              <Text fw={600} ta="right">
                {player2}: <span className="odds-badge">{formatOdds(odds.odds_p2)}</span>{' '}
                <Text span size="xs" c="dimmed">
                  ({formatChance(odds.p2_win_probability ?? 0)})
                </Text>
              </Text>
            </Group>
          ) : (
            <Text size="sm" c="dimmed">
              Za mało danych: każdy zawodnik musi mieć {odds.matches_required} rozegranych meczów ({player1}: {odds.p1_matches_used},{' '}
              {player2}: {odds.p2_matches_used}).
            </Text>
          )}
        </Paper>
      )}

      <SegmentedControl
        fullWidth
        value={mode}
        onChange={(value) => setMode(value as 'sets' | 'walkover')}
        data={[
          { label: 'Wynik', value: 'sets' },
          { label: 'Walkower', value: 'walkover' },
        ]}
      />

      {mode === 'sets' ? (
        <Stack gap="xs">
          <div style={{ display: 'grid', gridTemplateColumns: GRID, gap: '0.5rem', alignItems: 'end' }}>
            <span />
            <Text size="sm" fw={600} truncate ta="center">
              {player1}
            </Text>
            <span />
            <Text size="sm" fw={600} truncate ta="center">
              {player2}
            </Text>
          </div>

          {values.map((row, index) => {
            const state = race.rows[index]
            return (
              <div key={index}>
                <div style={{ display: 'grid', gridTemplateColumns: GRID, gap: '0.5rem', alignItems: 'center' }}>
                  <Text size="sm" c={state.disabled ? 'dimmed' : undefined}>
                    {index + 1} set
                  </Text>
                  <NumberInput
                    hideControls
                    min={0}
                    max={99}
                    allowDecimal={false}
                    allowNegative={false}
                    inputMode="numeric"
                    placeholder="0"
                    aria-label={`Set ${index + 1}: punkty ${player1}`}
                    value={row.p1}
                    disabled={state.disabled}
                    error={state.error !== null}
                    onChange={(value) => setField(index, 'p1', value)}
                    styles={{ input: { textAlign: 'center' } }}
                  />
                  <Text ta="center" c="dimmed">
                    :
                  </Text>
                  <NumberInput
                    hideControls
                    min={0}
                    max={99}
                    allowDecimal={false}
                    allowNegative={false}
                    inputMode="numeric"
                    placeholder="0"
                    aria-label={`Set ${index + 1}: punkty ${player2}`}
                    value={row.p2}
                    disabled={state.disabled}
                    error={state.error !== null}
                    onChange={(value) => setField(index, 'p2', value)}
                    styles={{ input: { textAlign: 'center' } }}
                  />
                </div>
                {state.error && (
                  <Text size="xs" c="red" mt={4}>
                    {state.error}
                  </Text>
                )}
              </div>
            )
          })}

          <Text mt="xs" fw={600} c={winnerName ? 'var(--accent)' : 'dimmed'}>
            {winnerName
              ? `Wynik ${race.p1Sets}:${race.p2Sets}, wygrywa ${winnerName}`
              : `Wpisuj sety po kolei, aż ktoś wygra ${setsToWin}.`}
          </Text>
        </Stack>
      ) : (
        <Stack gap="xs">
          <Text size="sm">Kto wygrał walkowerem?</Text>
          {[match.player1_id, match.player2_id].map((id, i) =>
            id === null ? null : (
              <Button
                key={id}
                variant={walkoverWinner === id ? 'filled' : 'light'}
                color={walkoverWinner === id ? undefined : 'gray'}
                onClick={() => {
                  setWalkoverWinner(id)
                  setServerError(null)
                }}
              >
                {i === 0 ? player1 : player2}
              </Button>
            ),
          )}
          <Text size="xs" c="dimmed">
            Walkower nie zmienia rankingu Elo.
          </Text>
        </Stack>
      )}

      {serverError && (
        <Alert color="red" title="Nie udało się zapisać">
          {serverError}
        </Alert>
      )}

      <Group justify="flex-end">
        <Button variant="subtle" color="gray" onClick={onClose}>
          Anuluj
        </Button>
        <Button onClick={submit} disabled={!canSave} loading={save.isPending}>
          Zapisz wynik
        </Button>
      </Group>
    </Stack>
  )
}
