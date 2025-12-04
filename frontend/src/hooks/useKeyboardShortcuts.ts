'use client'

import { useEffect, useCallback } from 'react'

type ModifierKey = 'meta' | 'ctrl' | 'alt' | 'shift'

interface ShortcutConfig {
  key: string
  modifiers?: ModifierKey[]
  callback: (event: KeyboardEvent) => void
  enabled?: boolean
  preventDefault?: boolean
}

/**
 * Hook to register global keyboard shortcuts
 */
export function useKeyboardShortcuts(shortcuts: ShortcutConfig[]) {
  const handleKeyDown = useCallback(
    (event: KeyboardEvent) => {
      for (const shortcut of shortcuts) {
        if (shortcut.enabled === false) continue

        const keyMatch = event.key.toLowerCase() === shortcut.key.toLowerCase()
        if (!keyMatch) continue

        const modifiers = shortcut.modifiers || []
        const metaMatch = modifiers.includes('meta') === event.metaKey
        const ctrlMatch = modifiers.includes('ctrl') === event.ctrlKey
        const altMatch = modifiers.includes('alt') === event.altKey
        const shiftMatch = modifiers.includes('shift') === event.shiftKey

        if (metaMatch && ctrlMatch && altMatch && shiftMatch) {
          if (shortcut.preventDefault !== false) {
            event.preventDefault()
          }
          shortcut.callback(event)
          break
        }
      }
    },
    [shortcuts]
  )

  useEffect(() => {
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [handleKeyDown])
}

/**
 * Hook for common application shortcuts
 */
export function useAppShortcuts({
  onToggleCommandPalette,
  onToggleSidebar,
  onToggleTheme,
}: {
  onToggleCommandPalette?: () => void
  onToggleSidebar?: () => void
  onToggleTheme?: () => void
}) {
  useKeyboardShortcuts([
    {
      key: 'k',
      modifiers: ['meta'],
      callback: () => onToggleCommandPalette?.(),
      enabled: !!onToggleCommandPalette,
    },
    {
      key: 'k',
      modifiers: ['ctrl'],
      callback: () => onToggleCommandPalette?.(),
      enabled: !!onToggleCommandPalette,
    },
    {
      key: '/',
      modifiers: ['meta'],
      callback: () => onToggleSidebar?.(),
      enabled: !!onToggleSidebar,
    },
    {
      key: 't',
      modifiers: ['meta', 'shift'],
      callback: () => onToggleTheme?.(),
      enabled: !!onToggleTheme,
    },
  ])
}

export default useKeyboardShortcuts

