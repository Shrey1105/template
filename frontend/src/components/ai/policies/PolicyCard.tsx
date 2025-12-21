'use client'

import { useState, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Icons } from '@/components/ui/icons'

// ============================================================================
// Types
// ============================================================================

export interface PolicyCondition {
  field: string
  operator: string
  value: unknown
}

export interface PolicyAction {
  type: string
  value?: unknown
  params?: Record<string, unknown>
}

export interface PolicyDSL {
  conditions: PolicyCondition[]
  actions: PolicyAction[]
  match_mode?: 'all' | 'any'
  stop_on_match?: boolean
}

export interface Policy {
  id: string
  name: string
  description: string
  natural_language: string // Original user input
  policy_type: 'logical' | 'natural_language'
  dsl: PolicyDSL | null
  refined_instruction: string | null
  ai_instruction: string | null
  entity_name: string | null
  is_active: boolean
  priority: number
  tags: string[]
  created_at: string
  updated_at: string
  execution_count: number
  last_executed_at: string | null
}

interface PolicyCardProps {
  policy: Policy
  onEdit: (policy: Policy) => void
  onToggleStatus: (id: string, isActive: boolean) => void
  onDelete: (id: string) => void
  isExpanded?: boolean
}

// ============================================================================
// Helpers
// ============================================================================

const formatDate = (dateStr: string) => {
  return new Date(dateStr).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  })
}

const formatCondition = (condition: PolicyCondition) => {
  const opMap: Record<string, string> = {
    eq: '=',
    neq: '≠',
    gt: '>',
    lt: '<',
    gte: '≥',
    lte: '≤',
    in: '∈',
    not_in: '∉',
    contains: 'contains',
    matches: 'matches',
    is_null: 'is null',
    is_not_null: 'is not null',
  }
  const op = opMap[condition.operator] || condition.operator
  const val = Array.isArray(condition.value) 
    ? `[${condition.value.join(', ')}]` 
    : String(condition.value)
  return `${condition.field} ${op} ${val}`
}

// ============================================================================
// Component
// ============================================================================

export function PolicyCard({ policy, onEdit, onToggleStatus, onDelete, isExpanded: initialExpanded = false }: PolicyCardProps) {
  const [isExpanded, setIsExpanded] = useState(initialExpanded)
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false)

  const handleToggleExpand = useCallback(() => {
    setIsExpanded((prev) => !prev)
  }, [])

  const handleDelete = useCallback(() => {
    if (showDeleteConfirm) {
      onDelete(policy.id)
      setShowDeleteConfirm(false)
    } else {
      setShowDeleteConfirm(true)
      // Auto-hide confirmation after 3 seconds
      setTimeout(() => setShowDeleteConfirm(false), 3000)
    }
  }, [showDeleteConfirm, onDelete, policy.id])

  const isLogical = policy.policy_type === 'logical'
  const hasExecution = policy.execution_count > 0

  return (
    <Card className={cn(
      'relative overflow-hidden transition-all duration-200',
      'hover:shadow-md',
      !policy.is_active && 'opacity-60'
    )}>
      {/* Type Badge - Top Right Corner */}
      <div className={cn(
        'absolute top-3 right-3 z-10',
        'flex items-center gap-1.5 px-2 py-1 rounded-full text-[10px] font-semibold uppercase',
        isLogical
          ? 'bg-blue-100 text-blue-700'
          : 'bg-purple-100 text-purple-700'
      )}>
        {isLogical ? (
          <>
            <Icons.layers className="h-3 w-3" />
            Logical
          </>
        ) : (
          <>
            <Icons.brain className="h-3 w-3" />
            Natural
          </>
        )}
      </div>

      <CardHeader className="pb-2">
        <div className="flex items-start gap-3 pr-20">
          {/* Status Indicator */}
          <div className={cn(
            'mt-1 h-2.5 w-2.5 rounded-full flex-shrink-0',
            policy.is_active ? 'bg-emerald-500' : 'bg-gray-300'
          )} />
          
          <div className="flex-1 min-w-0">
            <h3 className="font-semibold text-brand-navy line-clamp-1">
              {policy.name}
            </h3>
            <p className="text-sm text-muted-foreground mt-0.5 line-clamp-1">
              {policy.description || 'No description'}
            </p>
          </div>
        </div>
      </CardHeader>

      <CardContent className="pt-0">
        {/* Original Input Section */}
        <div className="mb-3">
          <div className="flex items-center gap-1.5 mb-1">
            <Icons.messageSquare className="h-3.5 w-3.5 text-muted-foreground" />
            <span className="text-xs font-medium text-muted-foreground">Your Input</span>
          </div>
          <p className="text-sm text-foreground bg-muted/50 rounded-md p-2 line-clamp-2">
            &ldquo;{policy.natural_language}&rdquo;
          </p>
        </div>

        {/* AI Instruction Section */}
        <div className="mb-3">
          <div className="flex items-center gap-1.5 mb-1">
            <Icons.sparkles className="h-3.5 w-3.5 text-brand-cornflower" />
            <span className="text-xs font-medium text-brand-cornflower">AI Uses</span>
          </div>
          <div className={cn(
            'text-sm rounded-md p-2 font-mono text-xs',
            isLogical ? 'bg-blue-50 text-blue-800' : 'bg-purple-50 text-purple-800'
          )}>
            <p className="line-clamp-2">
              {policy.ai_instruction || policy.refined_instruction || policy.natural_language}
            </p>
          </div>
        </div>

        {/* Expandable Details */}
        <AnimatePresence>
          {isExpanded && (
            <motion.div
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: 'auto', opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.2 }}
              className="overflow-hidden"
            >
              <div className="pt-3 border-t border-border space-y-3">
                {/* DSL Conditions (for logical type) */}
                {isLogical && policy.dsl && (
                  <div>
                    <div className="flex items-center gap-1.5 mb-2">
                      <Icons.listFilter className="h-3.5 w-3.5 text-muted-foreground" />
                      <span className="text-xs font-medium text-muted-foreground">
                        Conditions ({policy.dsl.match_mode === 'any' ? 'ANY' : 'ALL'})
                      </span>
                    </div>
                    <div className="space-y-1">
                      {policy.dsl.conditions.map((cond, idx) => (
                        <div key={idx} className="flex items-center gap-2 text-xs">
                          <span className="text-muted-foreground">{idx + 1}.</span>
                          <code className="bg-muted px-1.5 py-0.5 rounded font-mono">
                            {formatCondition(cond)}
                          </code>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* DSL Actions */}
                {isLogical && policy.dsl && (
                  <div>
                    <div className="flex items-center gap-1.5 mb-2">
                      <Icons.zap className="h-3.5 w-3.5 text-muted-foreground" />
                      <span className="text-xs font-medium text-muted-foreground">Actions</span>
                    </div>
                    <div className="flex flex-wrap gap-1">
                      {policy.dsl.actions.map((action, idx) => {
                        const valueStr = action.value != null ? String(action.value).substring(0, 20) : null
                        return (
                          <span
                            key={idx}
                            className="inline-flex items-center px-2 py-0.5 rounded text-xs bg-emerald-100 text-emerald-700"
                          >
                            {action.type}
                            {valueStr && `: ${valueStr}`}
                          </span>
                        )
                      })}
                    </div>
                  </div>
                )}

                {/* Refined Instruction (for natural language type) */}
                {!isLogical && policy.refined_instruction && (
                  <div>
                    <div className="flex items-center gap-1.5 mb-2">
                      <Icons.fileText className="h-3.5 w-3.5 text-muted-foreground" />
                      <span className="text-xs font-medium text-muted-foreground">
                        Refined Instruction
                      </span>
                    </div>
                    <p className="text-xs text-foreground bg-muted/50 rounded-md p-2">
                      {policy.refined_instruction}
                    </p>
                  </div>
                )}

                {/* Entity & Tags */}
                <div className="flex flex-wrap gap-2 items-center">
                  {policy.entity_name && (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs bg-amber-100 text-amber-700">
                      <Icons.building className="h-3 w-3" />
                      {policy.entity_name}
                    </span>
                  )}
                  {policy.tags.map((tag) => (
                    <span
                      key={tag}
                      className="px-2 py-0.5 rounded text-xs bg-muted text-muted-foreground"
                    >
                      #{tag}
                    </span>
                  ))}
                </div>

                {/* Stats */}
                <div className="flex items-center gap-4 text-xs text-muted-foreground pt-2 border-t">
                  <span className="flex items-center gap-1">
                    <Icons.barChart className="h-3.5 w-3.5" />
                    {policy.execution_count} executions
                  </span>
                  {hasExecution && policy.last_executed_at && (
                    <span className="flex items-center gap-1">
                      <Icons.clock className="h-3.5 w-3.5" />
                      Last: {formatDate(policy.last_executed_at)}
                    </span>
                  )}
                  <span className="flex items-center gap-1">
                    Priority: {policy.priority}
                  </span>
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Footer Actions */}
        <div className="flex items-center justify-between mt-3 pt-3 border-t border-border">
          <div className="flex items-center gap-2 text-xs text-muted-foreground">
            <span>Created {formatDate(policy.created_at)}</span>
          </div>
          
          <div className="flex items-center gap-1">
            <Button
              variant="ghost"
              size="icon-sm"
              onClick={handleToggleExpand}
              title={isExpanded ? 'Collapse' : 'Expand'}
            >
              <Icons.chevronDown className={cn(
                'h-4 w-4 transition-transform',
                isExpanded && 'rotate-180'
              )} />
            </Button>
            <Button
              variant="ghost"
              size="icon-sm"
              onClick={() => onEdit(policy)}
              title="Edit policy"
            >
              <Icons.pencil className="h-4 w-4" />
            </Button>
            <Button
              variant="ghost"
              size="icon-sm"
              onClick={() => onToggleStatus(policy.id, policy.is_active)}
              title={policy.is_active ? 'Deactivate' : 'Activate'}
            >
              {policy.is_active ? (
                <Icons.eyeOff className="h-4 w-4" />
              ) : (
                <Icons.eye className="h-4 w-4" />
              )}
            </Button>
            <Button
              variant="ghost"
              size="icon-sm"
              onClick={handleDelete}
              className={cn(
                'transition-colors',
                showDeleteConfirm && 'text-red-500 bg-red-50 hover:bg-red-100'
              )}
              title={showDeleteConfirm ? 'Click again to confirm delete' : 'Delete'}
            >
              <Icons.trash className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

