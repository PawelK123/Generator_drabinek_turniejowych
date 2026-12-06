// Ranking Elo z małą zmianą w ostatnim turnieju w prawym górnym rogu liczby:
// zielone ▲ +34 albo czerwone ▼ −23.
interface Props {
  elo: number
  change: number | null // null: zawodnik nie rozegrał jeszcze żadnego meczu
  size?: string // rozmiar liczby Elo, np. '1.5rem'
}

export function EloValue({ elo, change, size = '1rem' }: Props) {
  const rounded = change === null ? null : Math.round(change)
  const direction = rounded === null || rounded === 0 ? 'same' : rounded > 0 ? 'up' : 'down'
  const label =
    rounded === null
      ? undefined
      : direction === 'up'
        ? `Elo wzrosło o ${rounded}`
        : direction === 'down'
          ? `Elo spadło o ${Math.abs(rounded)}`
          : 'Bez zmiany Elo'

  return (
    <span className="elo-value">
      <span className="elo-number" style={{ fontSize: size }}>
        {Math.round(elo)}
      </span>
      {/* miejsce na zmianę jest zawsze, także gdy jej nie ma, żeby liczby w kolumnie się nie przesuwały */}
      <span className={`elo-change elo-${direction}`} aria-label={label} title={label}>
        {direction === 'up' && `▲ +${rounded}`}
        {direction === 'down' && `▼ −${Math.abs(rounded ?? 0)}`}
        {rounded === 0 && '0'}
      </span>
    </span>
  )
}
