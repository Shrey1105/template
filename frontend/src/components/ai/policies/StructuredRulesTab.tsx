'use client'

import { useState, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { CardWatermark } from '@/components/ui/card-watermark'
import { Icons } from '@/components/ui/icons'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

interface Condition {
  id: string
  field: string
  operator: string
  value: string
}

interface Action {
  id: string
  type: string
  params?: Record<string, string>
}

const fieldOptions = [
  { value: 'amount', label: 'Transaction Amount' },
  { value: 'user_role', label: 'User Role' },
  { value: 'user_age_days', label: 'Account Age (days)' },
  { value: 'risk_score', label: 'Risk Score' },
  { value: 'status', label: 'Status' },
  { value: 'source', label: 'Source' },
]

const operatorOptions = [
  { value: 'equals', label: 'equals' },
  { value: 'not_equals', label: 'does not equal' },
  { value: 'greater_than', label: 'is greater than' },
  { value: 'less_than', label: 'is less than' },
  { value: 'contains', label: 'contains' },
]

const actionOptions = [
  { value: 'auto_approve', label: 'Auto-Approve', icon: Icons.checkCircle, color: 'emerald' },
  { value: 'auto_reject', label: 'Auto-Reject', icon: Icons.close, color: 'red' },
  { value: 'flag_review', label: 'Flag for Review', icon: Icons.eye, color: 'amber' },
  { value: 'notify', label: 'Send Notification', icon: Icons.bell, color: 'blue' },
  { value: 'escalate', label: 'Escalate', icon: Icons.arrowRight, color: 'purple' },
]

function generateId() {
  return `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`
}

export function StructuredRulesTab() {
  const [conditions, setConditions] = useState<Condition[]>([
    { id: generateId(), field: '', operator: '', value: '' }
  ])
  const [actions, setActions] = useState<Action[]>([])
  const [policyName, setPolicyName] = useState('')

  const addCondition = useCallback(() => {
    setConditions(prev => [...prev, { id: generateId(), field: '', operator: '', value: '' }])
  }, [])

  const removeCondition = useCallback((id: string) => {
    setConditions(prev => prev.filter(c => c.id !== id))
  }, [])

  const updateCondition = useCallback((id: string, updates: Partial<Condition>) => {
    setConditions(prev => prev.map(c => c.id === id ? { ...c, ...updates } : c))
  }, [])

  const toggleAction = useCallback((type: string) => {
    setActions(prev => {
      const exists = prev.find(a => a.type === type)
      if (exists) {
        return prev.filter(a => a.type !== type)
      }
      return [...prev, { id: generateId(), type }]
    })
  }, [])

  const isActionSelected = (type: string) => actions.some(a => a.type === type)

  const isValid = conditions.some(c => c.field && c.operator && c.value) && actions.length > 0

  const handleSave = () => {
    // TODO: Call API to save structured policy
    // await savePolicy({ name: policyName, conditions, actions })
    void policyName // Suppress unused variable warning
  }

  return (
    <div className="space-y-6">
      {/* Policy Name */}
      <Card className="relative overflow-hidden">
        <CardWatermark opacity={2} scale={0.8} />
        <CardContent className="relative z-10 pt-6">
          <div className="space-y-2">
            <Label htmlFor="policy-name">Policy Name</Label>
            <Input
              id="policy-name"
              value={policyName}
              onChange={(e) => setPolicyName(e.target.value)}
              placeholder="Enter a descriptive name for this policy..."
            />
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Conditions */}
        <Card className="relative overflow-hidden">
          <CardWatermark opacity={2} scale={0.9} />
          <CardHeader className="relative z-10">
            <CardTitle className="flex items-center gap-2">
              <Icons.filter className="h-5 w-5 text-blue-500" strokeWidth={1.5} />
              Conditions
            </CardTitle>
            <CardDescription>
              Define when this policy should trigger.
            </CardDescription>
          </CardHeader>
          <CardContent className="relative z-10 space-y-4">
            <AnimatePresence>
              {conditions.map((condition, idx) => (
                <motion.div
                  key={condition.id}
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                  className={cn(
                    'rounded-xl border border-border/50 bg-white/50 p-4',
                    'space-y-3'
                  )}
                >
                  {idx > 0 && (
                    <div className="flex items-center gap-2 text-xs text-muted-foreground">
                      <div className="h-px flex-1 bg-border/50" />
                      <span className="font-medium">AND</span>
                      <div className="h-px flex-1 bg-border/50" />
                    </div>
                  )}

                  <div className="grid gap-3 sm:grid-cols-3">
                    <Select
                      value={condition.field}
                      onValueChange={(v) => updateCondition(condition.id, { field: v })}
                    >
                      <SelectTrigger>
                        <SelectValue placeholder="Select field..." />
                      </SelectTrigger>
                      <SelectContent>
                        {fieldOptions.map(opt => (
                          <SelectItem key={opt.value} value={opt.value}>
                            {opt.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>

                    <Select
                      value={condition.operator}
                      onValueChange={(v) => updateCondition(condition.id, { operator: v })}
                    >
                      <SelectTrigger>
                        <SelectValue placeholder="Operator..." />
                      </SelectTrigger>
                      <SelectContent>
                        {operatorOptions.map(opt => (
                          <SelectItem key={opt.value} value={opt.value}>
                            {opt.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>

                    <div className="flex gap-2">
                      <Input
                        value={condition.value}
                        onChange={(e) => updateCondition(condition.id, { value: e.target.value })}
                        placeholder="Value..."
                        className="flex-1"
                      />
                      {conditions.length > 1 && (
                        <Button
                          variant="ghost"
                          size="icon-sm"
                          onClick={() => removeCondition(condition.id)}
                          className="text-muted-foreground hover:text-red-500"
                        >
                          <Icons.trash className="h-4 w-4" />
                        </Button>
                      )}
                    </div>
                  </div>
                </motion.div>
              ))}
            </AnimatePresence>

            <Button
              variant="outline"
              onClick={addCondition}
              className="w-full"
            >
              <Icons.plus className="mr-2 h-4 w-4" />
              Add Condition
            </Button>
          </CardContent>
        </Card>

        {/* Actions */}
        <Card className="relative overflow-hidden">
          <CardWatermark opacity={2} scale={0.9} />
          <CardHeader className="relative z-10">
            <CardTitle className="flex items-center gap-2">
              <Icons.zap className="h-5 w-5 text-emerald-500" strokeWidth={1.5} />
              Actions
            </CardTitle>
            <CardDescription>
              What should happen when conditions are met?
            </CardDescription>
          </CardHeader>
          <CardContent className="relative z-10 space-y-3">
            {actionOptions.map((action) => {
              const Icon = action.icon
              const isSelected = isActionSelected(action.value)
              
              return (
                <button
                  key={action.value}
                  onClick={() => toggleAction(action.value)}
                  className={cn(
                    'w-full flex items-center gap-3 rounded-xl p-4 text-left',
                    'border transition-all duration-200',
                    isSelected
                      ? `border-${action.color}-200 bg-${action.color}-50`
                      : 'border-border/50 bg-white/50 hover:border-border hover:bg-white'
                  )}
                >
                  <div className={cn(
                    'flex h-10 w-10 items-center justify-center rounded-lg',
                    isSelected
                      ? `bg-${action.color}-100 text-${action.color}-600`
                      : 'bg-muted/50 text-muted-foreground'
                  )}>
                    <Icon className="h-5 w-5" strokeWidth={1.5} />
                  </div>
                  <div className="flex-1">
                    <p className={cn(
                      'font-medium',
                      isSelected ? 'text-foreground' : 'text-muted-foreground'
                    )}>
                      {action.label}
                    </p>
                  </div>
                  {isSelected && (
                    <Icons.checkCircle className={`h-5 w-5 text-${action.color}-500`} strokeWidth={1.5} />
                  )}
                </button>
              )
            })}
          </CardContent>
        </Card>
      </div>

      {/* Save Button */}
      <div className="flex justify-end">
        <Button
          onClick={handleSave}
          disabled={!isValid || !policyName.trim()}
          variant="gradient"
          size="lg"
        >
          <Icons.check className="mr-2 h-4 w-4" />
          Create Policy
        </Button>
      </div>
    </div>
  )
}

