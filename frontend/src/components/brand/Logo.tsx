import React from 'react'
import Image from 'next/image'
import { cn } from '@/lib/utils'

interface LogoProps {
  className?: string
  /**
   * 'dark' uses the navy logo (for light backgrounds)
   * 'light' uses the white logo (for dark backgrounds)
   */
  variant?: 'dark' | 'light'
  /**
   * Width of the logo in pixels. Height is auto-calculated (aspect ratio ~3.78:1)
   */
  width?: number
}

/**
 * The full Supervity wordmark logo.
 * Use `variant="dark"` on light backgrounds, `variant="light"` on dark backgrounds.
 */
export function Logo({ className, variant = 'dark', width = 150 }: LogoProps) {
  const src = variant === 'light' 
    ? '/logos/logo-full-light.svg' 
    : '/logos/logo-full-dark.svg'

  // Original aspect ratio is 567:150 ≈ 3.78
  const height = Math.round(width / 3.78)

  return (
    <Image
      src={src}
      alt="Supervity"
      width={width}
      height={height}
      className={cn('shrink-0', className)}
      priority
    />
  )
}

export default Logo

