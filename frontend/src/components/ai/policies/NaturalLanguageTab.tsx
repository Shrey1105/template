'use client'

import { useState, useCallback } from 'react'
import { motion } from 'framer-motion'
import { cn } from '@/lib/utils'
import { apiClient } from '@/lib/api-client'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { CardWatermark } from '@/components/ui/card-watermark'
import { Icons } from '@/components/ui/icons'

interface PolicyDSL {
  conditions: Array<{
    field: string
    operator: string
    value: unknown
  }>
  actions: Array<{
    type: string
    params?: Record<string, unknown>
  }>
}

interface NaturalLanguageTabProps {
  onPolicyCreate?: (policy: { naturalLanguage: string; dsl: PolicyDSL }) => void
}

export function NaturalLanguageTab({ onPolicyCreate }: NaturalLanguageTabProps) {
  const [input, setInput] = useState('')
  const [preview, setPreview] = useState<PolicyDSL | null>(null)
  const [isTranslating, setIsTranslating] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleTranslate = useCallback(async () => {
    if (!input.trim()) return

    setIsTranslating(true)
    setError(null)

    try {
      const data = await apiClient.post<{ dsl: PolicyDSL }>('/api/ai/policies/translate', {
        natural_language: input,
      })
      setPreview(data.dsl)
    } catch {
      setError('Failed to translate policy. Please try again.')
    } finally {
      setIsTranslating(false)
    }
  }, [input])

  const handleSave = useCallback(() => {
    if (!preview || !input.trim()) return
    onPolicyCreate?.({ naturalLanguage: input, dsl: preview })
    setInput('')
    setPreview(null)
  }, [input, preview, onPolicyCreate])

  // Example policies for inspiration
  const examples = [
    "If the transaction amount is less than $100, auto-approve it",
    "Flag for review any request from new users in the first 7 days",
    "Notify the admin when more than 5 failed logins occur in 1 hour",
    "Auto-reject transactions flagged as high-risk by the ML model",
  ]

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      {/* Input Section */}
      <Card className="relative overflow-hidden">
        <CardWatermark opacity={2} scale={0.9} />
        <CardHeader className="relative z-10">
          <CardTitle className="flex items-center gap-2">
            <Icons.messageSquare className="h-5 w-5 text-brand-cornflower" strokeWidth={1.5} />
            Write Your Policy
          </CardTitle>
          <CardDescription>
            Describe your business rule in plain English. Our AI will translate it.
          </CardDescription>
        </CardHeader>
        <CardContent className="relative z-10 space-y-4">
          <div className="space-y-2">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Example: If the amount is less than $50, auto-approve the transaction..."
              className={cn(
                'w-full min-h-[160px] rounded-xl border border-border/50 bg-white/80 p-4',
                'text-sm text-foreground placeholder:text-muted-foreground',
                'resize-none focus:outline-none focus:ring-2 focus:ring-brand-cornflower/50',
                'transition-all duration-200'
              )}
            />
          </div>

          {error && (
            <div className="flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
              <Icons.alertCircle className="h-4 w-4" />
              {error}
            </div>
          )}

          <div className="flex items-center gap-3">
            <Button
              onClick={handleTranslate}
              disabled={!input.trim() || isTranslating}
              variant="gradient"
              className="flex-1"
            >
              {isTranslating ? (
                <>
                  <Icons.loader className="mr-2 h-4 w-4 animate-spin" />
                  Translating...
                </>
              ) : (
                <>
                  <Icons.sparkles className="mr-2 h-4 w-4" strokeWidth={1.5} />
                  Translate to Rules
                </>
              )}
            </Button>
          </div>

          {/* Examples */}
          <div className="pt-4 border-t border-border/50">
            <p className="text-xs font-medium text-muted-foreground mb-2">
              Try an example:
            </p>
            <div className="flex flex-wrap gap-2">
              {examples.map((example, idx) => (
                <button
                  key={idx}
                  onClick={() => setInput(example)}
                  className={cn(
                    'text-xs text-left px-3 py-1.5 rounded-full',
                    'bg-brand-cornflower/10 text-brand-navy',
                    'hover:bg-brand-cornflower/20 transition-colors',
                    'truncate max-w-[200px]'
                  )}
                  title={example}
                >
                  {example.slice(0, 40)}...
                </button>
              ))}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Preview Section */}
      <Card className="relative overflow-hidden">
        <CardWatermark opacity={2} scale={0.9} />
        <CardHeader className="relative z-10">
          <CardTitle className="flex items-center gap-2">
            <Icons.layers className="h-5 w-5 text-brand-purple" strokeWidth={1.5} />
            Generated Rules
          </CardTitle>
          <CardDescription>
            AI-translated policy structure ready for execution.
          </CardDescription>
        </CardHeader>
        <CardContent className="relative z-10">
          {preview ? (
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              className="space-y-4"
            >
              {/* Conditions */}
              <div className="space-y-2">
                <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  Conditions
                </p>
                <div className="space-y-2">
                  {preview.conditions.map((condition, idx) => (
                    <div
                      key={idx}
                      className={cn(
                        'flex items-center gap-2 rounded-lg p-3',
                        'bg-blue-50 border border-blue-100'
                      )}
                    >
                      <Icons.filter className="h-4 w-4 text-blue-600" strokeWidth={1.5} />
                      <span className="text-sm">
                        <span className="font-medium text-blue-900">{condition.field}</span>
                        <span className="text-blue-600 mx-1">{condition.operator.replace('_', ' ')}</span>
                        <span className="font-mono text-blue-800">{String(condition.value)}</span>
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Actions */}
              <div className="space-y-2">
                <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  Actions
                </p>
                <div className="space-y-2">
                  {preview.actions.map((action, idx) => (
                    <div
                      key={idx}
                      className={cn(
                        'flex items-center gap-2 rounded-lg p-3',
                        'bg-emerald-50 border border-emerald-100'
                      )}
                    >
                      <Icons.zap className="h-4 w-4 text-emerald-600" strokeWidth={1.5} />
                      <span className="text-sm font-medium text-emerald-900">
                        {action.type.replace('_', ' ').replace(/\b\w/g, c => c.toUpperCase())}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Save Button */}
              <Button
                onClick={handleSave}
                variant="default"
                className="w-full mt-4"
              >
                <Icons.check className="mr-2 h-4 w-4" />
                Save Policy
              </Button>
            </motion.div>
          ) : (
            <div className="flex flex-col items-center justify-center py-12 text-center">
              <div className={cn(
                'mb-4 flex h-16 w-16 items-center justify-center rounded-2xl',
                'bg-gradient-to-br from-brand-cornflower/20 to-brand-purple/20'
              )}>
                <Icons.sparkles className="h-8 w-8 text-brand-cornflower" strokeWidth={1.5} />
              </div>
              <p className="text-sm text-muted-foreground">
                Write a policy and click &quot;Translate&quot; to see the generated rules.
              </p>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

