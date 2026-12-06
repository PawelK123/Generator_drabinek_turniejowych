// Prosty znak: fragment drabinki turniejowej (dwie gałęzie łączące się w jedną).
export function Logo({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <path
        d="M4 6h8a4 4 0 0 1 4 4v3M4 26h8a4 4 0 0 0 4-4v-3M16 16h12"
        stroke="var(--accent)"
        strokeWidth="3"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}
