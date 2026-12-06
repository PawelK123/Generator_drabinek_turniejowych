import {
  ActionIcon,
  Alert,
  Badge,
  Button,
  Group,
  Modal,
  Paper,
  SimpleGrid,
  Skeleton,
  Stack,
  Text,
  TextInput,
  Title,
} from '@mantine/core'
import { useDisclosure } from '@mantine/hooks'
import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { CreateTournamentModal } from '../components/CreateTournamentModal.tsx'
import { useTournaments } from '../hooks/useTournaments.ts'
import type { Tournament, TournamentStatus } from '../types/api.ts'
import { describeStage, STATUS } from '../utils/format.ts'

const formatDate = (iso: string) => new Date(iso).toLocaleDateString('pl-PL')

// Ile najnowszych turniejów pokazują kafelki; resztę znajdziesz w wyszukiwarce lub na pełnej liście.
const PREVIEW_LIMIT = 6

// Kolejność grup na liście: najpierw to, co trwa, na końcu historia.
const GROUPS: { status: TournamentStatus; title: string }[] = [
  { status: 'in_progress', title: 'W toku' },
  { status: 'draft', title: 'W przygotowaniu' },
  { status: 'finished', title: 'Zakończone' },
]

function TournamentRow({ tournament }: { tournament: Tournament }) {
  const format = tournament.stages.map(describeStage).join(' → ') || 'Brak etapów'
  const [expanded, setExpanded] = useState(false)
  const [truncated, setTruncated] = useState(false)
  const formatRef = useRef<HTMLParagraphElement>(null)

  // opis ucięty wielokropkiem = jest co rozwijać; sprawdzamy to po każdej zmianie szerokości
  useEffect(() => {
    const el = formatRef.current
    if (!el || expanded) return
    const check = () => setTruncated(el.scrollWidth > el.clientWidth)
    check()
    const observer = new ResizeObserver(check)
    observer.observe(el)
    return () => observer.disconnect()
  }, [format, expanded])

  return (
    <Link to={`/tournaments/${tournament.id}`} className="pick-row">
      <Group justify="space-between" wrap="nowrap" gap="sm" align="flex-start">
        <div style={{ minWidth: 0 }}>
          <Text fw={500} truncate>
            {tournament.name}
          </Text>
          <Group gap={4} wrap="nowrap" align="flex-start">
            <Text ref={formatRef} size="sm" c="dimmed" truncate={expanded ? undefined : 'end'}>
              {format}
            </Text>
            {(truncated || expanded) && (
              <ActionIcon
                variant="subtle"
                color="gray"
                size="sm"
                aria-expanded={expanded}
                aria-label={expanded ? 'Zwiń opis turnieju' : 'Pokaż pełny opis turnieju'}
                onClick={(e) => {
                  e.preventDefault() // wiersz jest linkiem; klik w kropki tylko rozwija opis
                  e.stopPropagation()
                  setExpanded((value) => !value)
                }}
              >
                {expanded ? '▴' : '▾'}
              </ActionIcon>
            )}
          </Group>
        </div>
        {/* stała szerokość i brak kurczenia: data i status zawsze w tym samym miejscu, niezależnie od opisu */}
        <Group gap="sm" wrap="nowrap" style={{ flexShrink: 0 }}>
          <Text size="sm" c="dimmed" w={84} ta="right" visibleFrom="xs" style={{ fontVariantNumeric: 'tabular-nums' }}>
            {formatDate(tournament.created_at)}
          </Text>
          <Badge variant="light" color={STATUS[tournament.status].color} size="sm" w={150}>
            {STATUS[tournament.status].label}
          </Badge>
        </Group>
      </Group>
    </Link>
  )
}

function TournamentCard({ tournament }: { tournament: Tournament }) {
  return (
    <Paper
      component={Link}
      to={`/tournaments/${tournament.id}`}
      p="lg"
      radius="xl"
      bg="var(--surface)"
      className="card-link"
    >
      <Stack gap="sm" align="flex-start">
        <Badge variant="light" color={STATUS[tournament.status].color} size="sm">
          {STATUS[tournament.status].label}
        </Badge>
        <Title order={3} fz="1.5rem">
          {tournament.name}
        </Title>
        <Text size="sm" c="dimmed">
          {tournament.stages.map(describeStage).join(' → ')}
        </Text>
        <Text size="sm" c="dimmed">
          Utworzono {formatDate(tournament.created_at)}
        </Text>
      </Stack>
    </Paper>
  )
}

// Pełna lista: wiersze pogrupowane według statusu.
function GroupedList({ tournaments }: { tournaments: Tournament[] }) {
  if (tournaments.length === 0) return <Text c="dimmed">Brak wyników.</Text>
  return (
    <>
      {GROUPS.map(({ status, title }) => {
        const inGroup = tournaments.filter((t) => t.status === status)
        if (inGroup.length === 0) return null
        return (
          <Paper key={status} p="lg" radius="xl" bg="var(--surface)">
            <Text fz="1.5rem" ff="var(--font-display)" mb="sm">
              {title} ({inGroup.length})
            </Text>
            <Stack gap={0}>
              {inGroup.map((t) => (
                <TournamentRow key={t.id} tournament={t} />
              ))}
            </Stack>
          </Paper>
        )
      })}
    </>
  )
}

export function TournamentsPage() {
  const [modalOpened, modal] = useDisclosure(false)
  const [allOpened, all] = useDisclosure(false)
  const [search, setSearch] = useState('')
  const { data: tournaments, isPending, error } = useTournaments()

  const words = search.toLowerCase().split(/\s+/).filter(Boolean)
  const visible = (tournaments ?? []).filter((t) => words.every((word) => t.name.toLowerCase().includes(word)))
  // bez wyszukiwania tylko najnowsze; przy wyszukiwaniu wszystkie pasujące
  const searching = words.length > 0
  const shown = searching ? visible : visible.slice(0, PREVIEW_LIMIT)
  const hiddenCount = visible.length - shown.length

  return (
    <Stack gap="lg">
      <Group justify="space-between" align="center" wrap="nowrap">
        <Title order={2} fz="clamp(2rem, 6vw, 3rem)">
          Turnieje
        </Title>
        <Button onClick={modal.open}>Nowy turniej</Button>
      </Group>

      {error ? (
        <Alert color="red" title="Nie udało się wczytać turniejów">
          {error.message}
        </Alert>
      ) : isPending || !tournaments ? (
        <Skeleton height={240} radius="xl" />
      ) : tournaments.length === 0 ? (
        <Paper p="xl" radius="xl" className="glow-card">
          <Stack gap="xs" align="flex-start">
            <Title order={3}>Zacznij od pierwszego turnieju</Title>
            <Text c="dimmed">Utwórz turniej, a potem zapiszesz do niego zawodników i rozlosujesz mecze.</Text>
            <Button onClick={modal.open}>Nowy turniej</Button>
          </Stack>
        </Paper>
      ) : (
        <>
          <Group wrap="nowrap" align="stretch">
            <TextInput
              style={{ flex: 1 }}
              placeholder="Szukaj turnieju po nazwie"
              value={search}
              onChange={(e) => setSearch(e.currentTarget.value)}
            />
            {tournaments.length > PREVIEW_LIMIT && (
              <Button variant="light" onClick={all.open}>
                Wszystkie ({tournaments.length})
              </Button>
            )}
          </Group>
          {visible.length === 0 ? (
            <Text c="dimmed">Brak wyników.</Text>
          ) : (
            <SimpleGrid cols={{ base: 1, sm: 2, lg: 3 }}>
              {shown.map((t) => (
                <TournamentCard key={t.id} tournament={t} />
              ))}
            </SimpleGrid>
          )}
          {!searching && hiddenCount > 0 && (
            <Text size="sm" c="dimmed">
              Pokazano {PREVIEW_LIMIT} najnowszych. Pozostałe ({hiddenCount}) znajdziesz wyszukiwarką lub w
              „Wszystkie".
            </Text>
          )}
        </>
      )}

      <Modal opened={allOpened} onClose={all.close} title="Wszystkie turnieje" fullScreen>
        <Stack gap="lg" maw={720} mx="auto" pb="xl">
          <TextInput
            placeholder="Szukaj turnieju po nazwie"
            value={search}
            onChange={(e) => setSearch(e.currentTarget.value)}
          />
          <GroupedList tournaments={visible} />
        </Stack>
      </Modal>

      <CreateTournamentModal opened={modalOpened} onClose={modal.close} />
    </Stack>
  )
}
