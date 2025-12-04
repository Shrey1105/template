'use client'

import { useEffect, useState, useRef } from 'react'
import { useInView } from 'framer-motion'

interface UseAnimatedNumberOptions {
  duration?: number
  delay?: number
  decimals?: number
  startOnView?: boolean
}

/**
 * Hook to animate a number from 0 to the target value
 * Uses requestAnimationFrame for smooth animation
 */
export function useAnimatedNumber(
  targetValue: number,
  options: UseAnimatedNumberOptions = {}
): { value: number; ref: React.RefObject<HTMLElement> } {
  const {
    duration = 1000,
    delay = 0,
    decimals = 0,
    startOnView = true,
  } = options

  const [value, setValue] = useState(0)
  const ref = useRef<HTMLElement>(null)
  const isInView = useInView(ref as React.RefObject<Element>, { once: true, amount: 0.5 })
  const hasAnimated = useRef(false)

  useEffect(() => {
    // Don't animate if we should wait for view and not in view yet
    if (startOnView && !isInView) return
    // Don't re-animate
    if (hasAnimated.current) return

    hasAnimated.current = true
    
    const startTime = performance.now() + delay
    let animationFrame: number

    const animate = (currentTime: number) => {
      const elapsed = currentTime - startTime

      if (elapsed < 0) {
        // Still in delay period
        animationFrame = requestAnimationFrame(animate)
        return
      }

      const progress = Math.min(elapsed / duration, 1)
      
      // Easing function: easeOutExpo for snappy feel
      const eased = 1 - Math.pow(2, -10 * progress)
      
      const current = eased * targetValue
      setValue(Number(current.toFixed(decimals)))

      if (progress < 1) {
        animationFrame = requestAnimationFrame(animate)
      } else {
        setValue(targetValue) // Ensure we end exactly at target
      }
    }

    animationFrame = requestAnimationFrame(animate)

    return () => {
      if (animationFrame) {
        cancelAnimationFrame(animationFrame)
      }
    }
  }, [targetValue, duration, delay, decimals, isInView, startOnView])

  return { value, ref: ref as React.RefObject<HTMLElement> }
}

/**
 * Hook to format animated numbers with suffixes (K, M, B)
 */
export function useFormattedAnimatedNumber(
  targetValue: number,
  options: UseAnimatedNumberOptions = {}
): { displayValue: string; ref: React.RefObject<HTMLElement> } {
  const { value, ref } = useAnimatedNumber(targetValue, options)

  const formatNumber = (num: number): string => {
    if (num >= 1_000_000_000) {
      return (num / 1_000_000_000).toFixed(1) + 'B'
    }
    if (num >= 1_000_000) {
      return (num / 1_000_000).toFixed(1) + 'M'
    }
    if (num >= 1_000) {
      return (num / 1_000).toFixed(1) + 'K'
    }
    return num.toString()
  }

  return { displayValue: formatNumber(value), ref }
}

export default useAnimatedNumber

