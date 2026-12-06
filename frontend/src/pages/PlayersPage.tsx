import { Alert, Button, Group, Paper, Skeleton, Stack, Table, Text, TextInput, Title } from '@mantine/core'
import { useDebouncedValue, useDisclosure } from '@mantine/hooks'
import { useMemo, useState } from 'react'
import { AddPlayerModal } from '../components/AddPlayerModal.tsx'
import { EloValue } from '../components/EloValue.tsx'
import { usePlayers } from '../hooks/usePlayers.ts'
import { byEloDesc } from '../utils/format.ts'
import type { Player } from '../types/api.ts'

const fullName = (p: Player) => `${p.first_name} ${p.last_name}`

export function PlayersPage() {
  const [search, setSearch] = useState('')
  // zapytanie do API wysyłamy dopiero po chwili od ostatniego znaku, a nie przy każdym klawiszu
  const [debounced] = useDebouncedValue(search, 250)
  const [modalOpened, modal] = useDisclosure(false)
  const { data, isPending, error } = usePlayers(debounced)
  const players = useMemo(() => (data ? [...data].sort(byEloDesc) : undefined), [data])

  return (
    <Stack gap="lg">
      <Group justify="space-between" align="center" wrap="nowrap">
        <Title order={2} fz="clamp(2rem, 6vw, 3rem)">
          Zawodnicy
        </Title>
        <Button onClick={modal.open}>Dodaj zawodnika</Button>
      </Group>

      <TextInput
        placeholder="Szukaj po imieniu, nazwisku lub klubie"
        value={search}
        onChange={(e) => setSearch(e.currentTarget.value)}
        size="md"
      />

      {error ? (
        <Alert color="red" title="Nie udało się wczytać zawodników">
          {error.message}
        </Alert>
      ) : isPending || !players ? (
        <Stack gap="xs">
          {[0, 1, 2, 3].map((i) => (
            <Skeleton key={i} height={56} radius="lg" />
          ))}
        </Stack>
      ) : players.length === 0 ? (
        <Paper p="xl" radius="xl" className="glow-card">
          <Stack gap="xs" align="flex-start">
            <Title order={3}>{debounced ? 'Brak wyników' : 'Zacznij od pierwszego zawodnika'}</Title>
            <Text c="dimmed">
              {debounced
                ? 'Żaden zawodnik nie pasuje do wyszukiwania.'
                : 'Dodaj zawodników, a potem zapiszesz ich do turnieju.'}
            </Text>
            {!debounced && <Button onClick={modal.open}>Dodaj zawodnika</Button>}
          </Stack>
        </Paper>
      ) : (
        <>
          {/* komputer: tabela */}
          <Paper radius="xl" p="md" className="glow-card" visibleFrom="sm">
            <Table verticalSpacing="sm" highlightOnHover>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Zawodnik</Table.Th>
                  <Table.Th>Klub</Table.Th>
                  <Table.Th ta="right">Elo</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {players.map((p) => (
                  <Table.Tr key={p.id}>
                    <Table.Td fw={500}>{fullName(p)}</Table.Td>
                    <Table.Td c={p.club ? 'var(--accent)' : 'dimmed'}>{p.club ?? '—'}</Table.Td>
                    <Table.Td ta="right" fw={600}>
                      <EloValue elo={p.elo} change={p.elo_change} />
                    </Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          </Paper>

          {/* telefon: karty */}
          <Stack gap="xs" hiddenFrom="sm">
            {players.map((p) => (
              <Paper key={p.id} p="md" radius="xl" bg="var(--surface)">
                <Group justify="space-between" wrap="nowrap">
                  <div>
                    <Text fw={500}>{fullName(p)}</Text>
                    <Text size="sm" c={p.club ? 'var(--accent)' : 'dimmed'}>
                      {p.club ?? 'Bez klubu'}
                    </Text>
                  </div>
                  <EloValue elo={p.elo} change={p.elo_change} size="1.5rem" />
                </Group>
              </Paper>
            ))}
          </Stack>
        </>
      )}

      <AddPlayerModal opened={modalOpened} onClose={modal.close} />
    </Stack>
  )
}
