import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface ThemeStore {
  dark: boolean
  toggle: () => void
}

// Apply theme class immediately on module load (before React hydrates)
// to avoid a flash of wrong theme
function applyTheme(dark: boolean) {
  document.documentElement.classList.toggle('dark', dark)
}

export const useTheme = create<ThemeStore>()(
  persist(
    (set) => ({
      dark: true, // dark mode is the default
      toggle: () =>
        set((s) => {
          const next = !s.dark
          applyTheme(next)
          return { dark: next }
        }),
    }),
    {
      name: 'promptlens-theme',
      onRehydrateStorage: () => (state) => {
        // Apply persisted preference on reload; fall back to dark if no stored value
        applyTheme(state?.dark ?? true)
      },
    }
  )
)

// Apply dark class immediately on first load (before rehydration completes)
applyTheme(true)
