'use client'

import { cn } from '@/lib/utils'

/**
 * Skip to main content link for accessibility
 * Appears when focused (via keyboard navigation)
 */
export function SkipLink({ href = '#main-content' }: { href?: string }) {
  return (
    <a
      href={href}
      className={cn(
        "fixed top-0 left-0 z-[9999]",
        "px-4 py-2 m-2",
        "bg-brand-navy text-white",
        "font-medium text-sm rounded-lg",
        "transform -translate-y-full",
        "focus:translate-y-0",
        "transition-transform duration-200",
        "outline-none focus:ring-2 focus:ring-brand-cornflower focus:ring-offset-2"
      )}
    >
      Skip to main content
    </a>
  )
}

export default SkipLink

