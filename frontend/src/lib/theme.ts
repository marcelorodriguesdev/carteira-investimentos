import { useState } from 'react'

export type Theme = 'auto' | 'light' | 'dark'

function currentTheme(): Theme {
  const theme = document.documentElement.dataset.theme
  return theme === 'light' || theme === 'dark' ? theme : 'auto'
}

export function useTheme() {
  const [theme, setTheme] = useState(currentTheme)

  function change(newValue: Theme) {
    if (newValue === 'auto') delete document.documentElement.dataset.theme
    else document.documentElement.dataset.theme = newValue
    try {
      localStorage.setItem('theme', newValue)
    } catch {
      // Without storage, the theme lasts until reload.
    }
    setTheme(newValue)
  }

  return [theme, change] as const
}
