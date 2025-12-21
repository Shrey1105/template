'use client'

import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { cn } from '@/lib/utils'
import { Icons } from '@/components/ui/icons'

interface Tab {
  id: string
  label: string
  icon: React.ElementType
}

const tabs: Tab[] = [
  { id: 'natural', label: 'Natural Language', icon: Icons.messageSquare },
  { id: 'structured', label: 'Structured Rules', icon: Icons.layers },
  { id: 'matrix', label: 'Permission Matrix', icon: Icons.grid },
]

interface PolicyEditorProps {
  children: (activeTab: string) => React.ReactNode
}

export function PolicyEditor({ children }: PolicyEditorProps) {
  const [activeTab, setActiveTab] = useState('natural')

  return (
    <div className="space-y-6">
      {/* Tab Navigation */}
      <div className={cn(
        'inline-flex items-center gap-1 rounded-xl p-1',
        'bg-white/50 border border-border/50',
        'backdrop-blur-sm'
      )}>
        {tabs.map((tab) => {
          const isActive = activeTab === tab.id
          const Icon = tab.icon
          
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={cn(
                'relative flex items-center gap-2 rounded-lg px-4 py-2.5',
                'text-sm font-medium transition-all duration-200',
                'focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-cornflower/50',
                isActive
                  ? 'text-white'
                  : 'text-muted-foreground hover:text-foreground hover:bg-white/50'
              )}
            >
              {isActive && (
                <motion.div
                  layoutId="activeTab"
                  className="absolute inset-0 rounded-lg bg-brand-navy shadow-soft"
                  transition={{ type: 'spring', stiffness: 400, damping: 30 }}
                />
              )}
              <span className="relative z-10 flex items-center gap-2">
                <Icon className="h-4 w-4" strokeWidth={1.5} />
                <span className="hidden sm:inline">{tab.label}</span>
              </span>
            </button>
          )
        })}
      </div>

      {/* Tab Content */}
      <AnimatePresence mode="wait">
        <motion.div
          key={activeTab}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -10 }}
          transition={{ duration: 0.2 }}
        >
          {children(activeTab)}
        </motion.div>
      </AnimatePresence>
    </div>
  )
}

