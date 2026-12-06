import { Group, Paper, Stack, Text, TextInput, UnstyledButton } from '@mantine/core'
import { useState } from 'react'
import type { Player } from '../types/api.ts'
import { byEloDesc } from '../utils/format.ts'
import { EloValue } from './EloValue.tsx'

interface Props {
  players: Player[] // zawodnicy, których jeszcze nie ma na liście startowej
  onPick: (player: Player) => void
}

// Okno z rankingiem Elo o stałej wysokości: mieści się tyle zawodników, ile widać, resztę
// przewija się w dół. Kliknięcie zawodnika dodaje go do turnieju.
export function AvailablePlayers({ players, onPick }: Props) {
  const [search, setSearch] = useState('')

  const words = search.toLowerCase().split(/\s+/).filter(Boolean)
  const visible = [...players]
    .sort(byEloDesc)
    .filter((p) => {
      const text = `${p.first_name} ${p.last_name} ${p.club ?? ''}`.toLowerCase()
      return words.every((word) => text.includes(word))
    })

  return (
    <Paper p="lg" radius="xl" className="glow-card pick-panel">
      <Text fz="1.5rem" ff="var(--font-display)" mb="sm">
        Ranking zawodników ({players.length})
      </Text>
      <TextInput
        placeholder="Szukaj po imieniu, nazwisku lub klubie"
        value={search}
        onChange={(e) => setSearch(e.currentTarget.value)}
        mb="sm"
      />
      <div className="pick-scroll">
        {visible.length === 0 ? (
          <Text c="dimmed">
            {players.length === 0 ? 'Wszyscy zawodnicy są już na liście startowej.' : 'Brak wyników.'}
          </Text>
        ) : (
          <Stack gap={0}>
            {visible.map((p) => (
              <UnstyledButton
                key={p.id}
                className="pick-row"
                onClick={() => onPick(p)}
                aria-label={`Dodaj do turnieju: ${p.first_name} ${p.last_name}`}
              >
                <Group justify="space-between" wrap="nowrap" gap="sm">
                  <div>
                    <Text fw={500}>
                      {p.first_name} {p.last_name}
                    </Text>
                    <Text size="sm" c={p.club ? 'var(--accent)' : 'dimmed'}>
                      {p.club ?? 'Bez klubu'}
                    </Text>
                  </div>
                  <Group gap="sm" wrap="nowrap">
                    <EloValue elo={p.elo} change={p.elo_change} />
                    <Text c="var(--accent)" fz="1.25rem" aria-hidden="true">
                      +
                    </Text>
                  </Group>
                </Group>
              </UnstyledButton>
            ))}
          </Stack>
        )}
      </div>
    </Paper>
  )
}
