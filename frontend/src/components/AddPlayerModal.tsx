import { Button, Group, Modal, Stack, TextInput } from '@mantine/core'
import { useMediaQuery } from '@mantine/hooks'
import { notifications } from '@mantine/notifications'
import { useState, type FormEvent } from 'react'
import { ApiError } from '../api/client.ts'
import { useCreatePlayer } from '../hooks/usePlayers.ts'

interface Props {
  opened: boolean
  onClose: () => void
}

// Okno dodawania zawodnika (na telefonie na cały ekran).
export function AddPlayerModal({ opened, onClose }: Props) {
  const isMobile = useMediaQuery('(max-width: 48em)')
  const createPlayer = useCreatePlayer()
  const [firstName, setFirstName] = useState('')
  const [lastName, setLastName] = useState('')
  const [club, setClub] = useState('')
  const [errors, setErrors] = useState<{ firstName?: string; lastName?: string }>({})

  function close() {
    setFirstName('')
    setLastName('')
    setClub('')
    setErrors({})
    onClose()
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    const first = firstName.trim()
    const last = lastName.trim()
    const nextErrors = {
      firstName: first ? undefined : 'Wpisz imię',
      lastName: last ? undefined : 'Wpisz nazwisko',
    }
    setErrors(nextErrors)
    if (nextErrors.firstName || nextErrors.lastName) return

    createPlayer.mutate(
      { first_name: first, last_name: last, club: club.trim() || null },
      {
        onSuccess: () => {
          notifications.show({ title: 'Dodano zawodnika', message: `${first} ${last}` })
          close()
        },
        onError: (error) => {
          const message = error instanceof ApiError ? error.message : 'Nie udało się dodać zawodnika'
          notifications.show({ title: 'Błąd', message, color: 'red' })
        },
      },
    )
  }

  return (
    <Modal opened={opened} onClose={close} title="Dodaj zawodnika" fullScreen={isMobile} centered>
      <form onSubmit={submit}>
        <Stack gap="md">
          <TextInput
            label="Imię"
            placeholder="Jan"
            value={firstName}
            onChange={(e) => setFirstName(e.currentTarget.value)}
            error={errors.firstName}
            data-autofocus
          />
          <TextInput
            label="Nazwisko"
            placeholder="Kowalski"
            value={lastName}
            onChange={(e) => setLastName(e.currentTarget.value)}
            error={errors.lastName}
          />
          <TextInput
            label="Klub"
            description="Opcjonalnie"
            placeholder="KTS Kraków"
            value={club}
            onChange={(e) => setClub(e.currentTarget.value)}
          />
          <Group justify="flex-end" mt="sm">
            <Button variant="subtle" color="gray" onClick={close}>
              Anuluj
            </Button>
            <Button type="submit" loading={createPlayer.isPending}>
              Dodaj
            </Button>
          </Group>
        </Stack>
      </form>
    </Modal>
  )
}
