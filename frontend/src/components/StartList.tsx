import { ActionIcon, Button, Group, Paper, Stack, Text } from '@mantine/core'
import type { Player, TournamentEntry } from '../types/api.ts'
import { EloValue } from './EloValue.tsx'

interface Props {
  entries: TournamentEntry[]
  playersById: Map<number, Player> // do pokazania Elo
  canEdit: boolean // tylko przed rozpoczęciem turnieju
  onRemove: (playerId: number) => void
  manualOrder?: number[] // tryb ręcznego rozstawienia: kolejność id zawodników
  onMove?: (playerId: number, direction: -1 | 1) => void
  onOpenFull?: () => void // przycisk otwierający listę na cały ekran (brak = lista już jest na całym ekranie)
}

// Lista startowa: uzupełnia się na bieżąco po dodaniu zawodnika.
export function StartList({
  entries,
  playersById,
  canEdit,
  onRemove,
  manualOrder,
  onMove,
  onOpenFull,
}: Props) {
  // zawsze według aktualnego Elo (po starcie odświeża się po każdym zapisanym wyniku); w trybie ręcznym według własnej kolejności
  const rows = entries
    .map((entry) => ({ entry, player: playersById.get(entry.player.id) }))
    .sort((a, b) =>
      manualOrder
        ? manualOrder.indexOf(a.entry.player.id) - manualOrder.indexOf(b.entry.player.id)
        : (b.player?.elo ?? 0) - (a.player?.elo ?? 0) ||
          a.entry.player.last_name.localeCompare(b.entry.player.last_name, 'pl'),
    )

  return (
    <Paper p="lg" radius="xl" bg="var(--surface)" className={onOpenFull ? 'pick-fill' : undefined}>
      <Group justify="space-between" wrap="nowrap" mb="sm">
        <Text fz="1.5rem" ff="var(--font-display)">
          Lista startowa ({rows.length})
        </Text>
        {onOpenFull && (
          <Button variant="subtle" color="gray" size="compact-sm" onClick={onOpenFull}>
            Cały ekran ⤢
          </Button>
        )}
      </Group>
      <div className={onOpenFull ? 'pick-scroll' : undefined}>
        {rows.length === 0 ? (
          <Text c="dimmed">{canEdit ? 'Kliknij zawodnika w rankingu, żeby dodać go do turnieju.' : 'Brak zawodników.'}</Text>
        ) : (
          <Stack gap={0}>
            {rows.map(({ entry, player }, index) => (
              <Group
                key={entry.player.id}
                justify="space-between"
                wrap="nowrap"
                py="sm"
                style={index > 0 ? { borderTop: '1px solid rgba(255,255,255,0.08)' } : undefined}
              >
                <Group gap="sm" wrap="nowrap">
                  <Text c="dimmed" w={28} ta="right" style={{ fontVariantNumeric: 'tabular-nums' }}>
                    {index + 1}
                  </Text>
                  <div>
                    <Text fw={500}>
                      {entry.player.first_name} {entry.player.last_name}
                    </Text>
                    <Text size="sm" c={entry.player.club ? 'var(--accent)' : 'dimmed'}>
                      {entry.player.club ?? 'Bez klubu'}
                    </Text>
                  </div>
                </Group>
                <Group gap="xs" wrap="nowrap">
                  {player && <EloValue elo={player.elo} change={player.elo_change} />}
                  {canEdit && manualOrder && onMove && (
                    <>
                      <ActionIcon
                        variant="subtle"
                        color="gray"
                        size="lg"
                        aria-label={`Przesuń w górę: ${entry.player.first_name} ${entry.player.last_name}`}
                        style={{ visibility: index === 0 ? 'hidden' : 'visible' }}
                        onClick={() => onMove(entry.player.id, -1)}
                      >
                        ▲
                      </ActionIcon>
                      <ActionIcon
                        variant="subtle"
                        color="gray"
                        size="lg"
                        aria-label={`Przesuń w dół: ${entry.player.first_name} ${entry.player.last_name}`}
                        style={{ visibility: index === rows.length - 1 ? 'hidden' : 'visible' }}
                        onClick={() => onMove(entry.player.id, 1)}
                      >
                        ▼
                      </ActionIcon>
                    </>
                  )}
                  {canEdit && (
                    <ActionIcon
                      variant="subtle"
                      color="gray"
                      size="lg"
                      aria-label={`Usuń z turnieju: ${entry.player.first_name} ${entry.player.last_name}`}
                      onClick={() => onRemove(entry.player.id)}
                    >
                      <Text fz="1.5rem" lh={1} aria-hidden="true">
                        −
                      </Text>
                    </ActionIcon>
                  )}
                </Group>
              </Group>
            ))}
          </Stack>
        )}
      </div>
    </Paper>
  )
}
