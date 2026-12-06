interface Props {
  name: string // "Imię Nazwisko"
  club?: string | null
  seed?: number | null
  color?: string // kolor imienia i nazwiska (klub zawsze limonkowy, numer zawsze biały)
  bold?: boolean
}

// Imię (drobno, szare) i klub w górnej linii, nazwisko z numerem rozstawienia pod spodem.
// Nazwisko się skraca, a numer rozstawienia nigdy nie jest ucinany.
export function PlayerName({ name, club, seed, color, bold }: Props) {
  const space = name.indexOf(' ')
  const first = space === -1 ? '' : name.slice(0, space)
  const last = space === -1 ? name : name.slice(space + 1)
  return (
    <div className="player-name">
      <div className="player-first">
        {first}
        {club && <span className="club-tag">{club}</span>}
      </div>
      <div className="player-last" style={{ color, fontWeight: bold ? 700 : 400 }}>
        <span className="player-last-text">{last}</span>
        {seed != null && <span className="seed-tag">({seed})</span>}
      </div>
    </div>
  )
}
