import { createTheme } from '@mantine/core'

// Motyw Mantine zgodny z fundamentem w index.css: ciemny, jeden akcent (limonkowy),
// duże zaokrąglenia i czcionka systemowa.
export const theme = createTheme({
  primaryColor: 'lime',
  primaryShade: { light: 6, dark: 4 },
  autoContrast: true, // czarny tekst na jasnym akcencie
  defaultRadius: 'xl',
  fontFamily: '"Inter Variable", system-ui, -apple-system, "Segoe UI", sans-serif',
  headings: {
    fontFamily: '"Instrument Serif", Georgia, "Times New Roman", serif',
    fontWeight: '400',
  },
})
