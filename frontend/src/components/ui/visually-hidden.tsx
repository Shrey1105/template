import * as React from 'react'
import { cn } from '@/lib/utils'

/**
 * Visually hide content while keeping it accessible to screen readers
 */
export function VisuallyHidden({
  children,
  asChild,
  ...props
}: {
  children: React.ReactNode
  asChild?: boolean
} & React.HTMLAttributes<HTMLSpanElement>) {
  const Comp = asChild ? React.Fragment : 'span'
  
  return (
    <Comp
      {...(!asChild && {
        className: cn(
          "absolute w-px h-px p-0 -m-px overflow-hidden",
          "clip-[rect(0,0,0,0)] whitespace-nowrap border-0"
        ),
        ...props,
      })}
    >
      {children}
    </Comp>
  )
}

export default VisuallyHidden

