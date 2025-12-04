"use client"

import * as React from "react"
import { ResponsiveContainer } from "recharts"
import { cn } from "@/lib/utils"

// 1. Chart Container - Manages CSS Variables for Recharts
const ChartContainer = React.forwardRef<
  HTMLDivElement,
  React.HTMLAttributes<HTMLDivElement>
>(({ className, children, ...props }, ref) => {
  return (
    <div
      ref={ref}
      className={cn("w-full h-[350px]", className)}
      {...props}
    >
      <ResponsiveContainer width="100%" height="100%">
        {children as React.ReactElement}
      </ResponsiveContainer>
    </div>
  )
})
ChartContainer.displayName = "ChartContainer"

// 2. Custom Tooltip - Matches the "Glass" Card style
interface ChartTooltipProps {
  active?: boolean
  payload?: Array<{
    name?: string
    value?: number | string
    color?: string
  }>
  label?: string
}

const ChartTooltip = ({ active, payload, label }: ChartTooltipProps) => {
  if (!active || !payload || !payload.length) {
    return null
  }

  return (
    <div className="rounded-lg border border-white/10 bg-[#04060A]/90 p-3 shadow-xl backdrop-blur-md">
      <p className="mb-1 text-xs font-semibold text-brand-cornflower">{label}</p>
      {payload.map((item, index) => (
        <div key={index} className="flex items-center gap-2">
          <div 
            className="h-2 w-2 rounded-full" 
            style={{ backgroundColor: item.color }} 
          />
          <p className="text-xs text-white">
            <span className="font-medium">{item.name}:</span> {item.value}
          </p>
        </div>
      ))}
    </div>
  )
}

// 3. Theme Helper for Recharts
// You pass this to the specific chart component (Line, Bar, etc.)
const brandChartTheme = {
  blue: "hsl(var(--chart-1))",      // Navy
  cornflower: "hsl(var(--chart-2))", // Cornflower
  purple: "hsl(var(--chart-3))",     // Purple
  muted: "hsl(var(--chart-4))",      // Muted
  vibrant: "hsl(var(--chart-5))",    // Vibrant
}

export { ChartContainer, ChartTooltip, brandChartTheme }

