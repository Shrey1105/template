'use client'

import React from 'react'
import { cn } from '@/lib/utils'

interface VisualPatternProps {
  className?: string
  variant?: 'default' | 'subtle' | 'hero'
}

/**
 * Ambient light blobs for the "Luminous" aesthetic.
 * Refined for light mode with soft pastels and gentle movement.
 */
export function VisualPattern({ className, variant = 'default' }: VisualPatternProps) {
  const opacityClass = {
    default: 'opacity-20',
    subtle: 'opacity-10',
    hero: 'opacity-30',
  }[variant]

  return (
    <div 
      className={cn(
        "fixed inset-0 -z-10 overflow-hidden pointer-events-none",
        className
      )}
      aria-hidden="true"
    >
      <div className={cn("relative w-full h-full", opacityClass)}>
        {/* 
          BLOB 1: Top Right - Soft Cornflower
          Creates ambient "skylight" effect
        */}
        <div 
          className={cn(
            "absolute -top-[20%] -right-[10%]",
            "h-[600px] w-[600px] lg:h-[800px] lg:w-[800px]",
            "rounded-full",
            "bg-brand-cornflower/50",
            "blur-[150px]",
            "animate-blob"
          )}
        />
        
        {/* 
          BLOB 2: Bottom Left - Soft Purple
          Creates depth and warmth
        */}
        <div 
          className={cn(
            "absolute -bottom-[20%] -left-[10%]",
            "h-[500px] w-[500px] lg:h-[700px] lg:w-[700px]",
            "rounded-full",
            "bg-brand-purple/30",
            "blur-[150px]",
            "animate-blob-delayed"
          )}
        />

        {/* 
          BLOB 3: Center - Very subtle accent
          Adds subtle vibrancy to center of screen
        */}
        <div 
          className={cn(
            "absolute top-[30%] left-[40%]",
            "h-[400px] w-[400px]",
            "rounded-full",
            "bg-brand-cornflower/20",
            "blur-[120px]",
            "animate-float"
          )}
        />

        {/* Dark mode: Adjust blobs for dark backgrounds */}
        <div className="hidden dark:block">
          <div 
            className={cn(
              "absolute -top-[10%] -right-[5%]",
              "h-[600px] w-[600px]",
              "rounded-full",
              "bg-brand-purple",
              "blur-[120px]",
              "mix-blend-screen",
              "animate-blob"
            )}
          />
          <div 
            className={cn(
              "absolute top-[20%] -left-[10%]",
              "h-[500px] w-[500px]",
              "rounded-full",
              "bg-brand-navy",
              "blur-[100px]",
              "mix-blend-plus-lighter",
              "animate-blob-delayed"
            )}
          />
        </div>
      </div>
    </div>
  )
}

export default VisualPattern
