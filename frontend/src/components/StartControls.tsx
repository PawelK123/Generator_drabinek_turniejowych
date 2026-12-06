import { Button, Group, Modal, Paper, SegmentedControl, Stack, Text, Title } from '@mantine/core'
import { useDisclosure } from '@mantine/hooks'
import type { SeedingMode } from '../types/api.ts'
import { EloValue } from './EloValue.tsx'

export interface SummaryRow {
  id: number
  name: string
  club: string | null
  elo: number
  eloChange: number | null
}

export const SEEDING_LABEL: Record<SeedingMode, string> = {
  elo: 'według Elo',
  random: 'losowo',
  manual: 'ręcznie',
}

const SEEDING_HINT: Record<SeedingMode, string> = {
  elo: 'Zawodnik z najwyższym Elo dostaje numer 1, kolejni według rankingu.',
  random: 'Kolejność zostanie wylosowana przy starcie.',
  manual: 'Ustaw kolejność strzałkami na liście startowej: numer 1 to najwyżej rozstawiony.',
}

interface Props {
  mode: SeedingMode
  onModeChange: (mode: SeedingMode) => void
  playersCount: number
  tournamentName: string
  stageLabels: string[]
  summaryRows: SummaryRow[] // w kolejności rozstawienia (przy losowaniu: według Elo, bez numerów)
  starting: boolean
  onStart: () => void
  onTooFew: () => void // za mało zawodników, żeby zacząć
}

// Wybór sposobu rozstawienia i przycisk startu (z potwierdzeniem, bo po starcie skład jest zamknięty).
export function StartControls({
  mode,
  onModeChange,
  playersCount,
  tournamentName,
  stageLabels,
  summaryRows,
  starting,
  onStart,
  onTooFew,
}: Props) {
  const [confirming, confirm] = useDisclosure(false)

  function handleStartClick() {
    if (playersCount < 2) onTooFew()
    else confirm.open()
  }

  return (
    <Paper p="lg" radius="xl" bg="var(--surface)">
      <Stack gap="md">
        <Text fz="1.5rem" ff="var(--font-display)">
          Rozstawienie
        </Text>
        <SegmentedControl
          fullWidth
          value={mode}
          onChange={(value) => onModeChange(value as SeedingMode)}
          data={[
            { label: 'Według Elo', value: 'elo' },
            { label: 'Losowo', value: 'random' },
            { label: 'Ręcznie', value: 'manual' },
          ]}
        />
        <Text size="sm" c="dimmed">
          {SEEDING_HINT[mode]}
        </Text>
        <Button size="md" onClick={handleStartClick} loading={starting}>
          Rozpocznij turniej
        </Button>
      </Stack>

      <Modal opened={confirming} onClose={confirm.close} title="Podsumowanie turnieju" fullScreen>
        <Stack gap="lg" maw={720} mx="auto" pb="xl">
          <div>
            <Title order={2} fz="clamp(1.8rem, 5vw, 2.6rem)">
              {tournamentName}
            </Title>
            {stageLabels.map((label) => (
              <Text key={label} c="dimmed">
                {label}
              </Text>
            ))}
          </div>
          <Text>
            Zawodników: <b>{playersCount}</b> · Rozstawienie: <b>{SEEDING_LABEL[mode]}</b>
          </Text>
          {mode === 'random' && (
            <Text size="sm" c="dimmed">
              Kolejność zostanie wylosowana przy starcie, poniżej lista uczestników według Elo.
            </Text>
          )}
          <Paper p="lg" radius="xl" bg="var(--surface)">
            <Stack gap={0}>
              {summaryRows.map((row, index) => (
                <Group
                  key={row.id}
                  justify="space-between"
                  wrap="nowrap"
                  py="sm"
                  style={index > 0 ? { borderTop: '1px solid rgba(255,255,255,0.08)' } : undefined}
                >
                  <Group gap="sm" wrap="nowrap">
                    <Text c="dimmed" w={28} ta="right" style={{ fontVariantNumeric: 'tabular-nums' }}>
                      {mode === 'random' ? '' : index + 1}
                    </Text>
                    <div>
                      <Text fw={500}>{row.name}</Text>
                      <Text size="sm" c={row.club ? 'var(--accent)' : 'dimmed'}>
                        {row.club ?? 'Bez klubu'}
                      </Text>
                    </div>
                  </Group>
                  <EloValue elo={row.elo} change={row.eloChange} />
                </Group>
              ))}
            </Stack>
          </Paper>
          <Text c="dimmed" size="sm">
            Po rozpoczęciu nie zmienisz składu ani rozstawienia.
          </Text>
          <Group justify="flex-end">
            <Button variant="subtle" color="gray" onClick={confirm.close}>
              Wróć do edycji
            </Button>
            <Button
              size="md"
              loading={starting}
              onClick={() => {
                confirm.close()
                onStart()
              }}
            >
              Rozpocznij turniej
            </Button>
          </Group>
        </Stack>
      </Modal>
    </Paper>
  )
}
