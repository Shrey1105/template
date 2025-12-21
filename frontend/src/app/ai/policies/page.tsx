'use client'

import { useState, useEffect, useCallback } from 'react'
import { motion } from 'framer-motion'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { CardWatermark } from '@/components/ui/card-watermark'
import { Icons } from '@/components/ui/icons'
import { PolicyCard, type Policy } from '@/components/ai/policies/PolicyCard'
import { PolicyEditModal } from '@/components/ai/policies/PolicyEditModal'
import { NaturalLanguageTab } from '@/components/ai/policies/NaturalLanguageTab'
import { apiClient } from '@/lib/api-client'

// ============================================================================
// Animation Variants
// ============================================================================

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.05 },
  },
}

const itemVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0 },
}

// ============================================================================
// Filter Types
// ============================================================================

type FilterType = 'all' | 'active' | 'inactive' | 'logical' | 'natural_language'
type SortType = 'newest' | 'oldest' | 'priority' | 'name' | 'executions'

// ============================================================================
// Page Component
// ============================================================================

export default function AIPoliciesPage() {
  const [policies, setPolicies] = useState<Policy[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [view, setView] = useState<'create' | 'list'>('list')
  const [editingPolicy, setEditingPolicy] = useState<Policy | null>(null)
  const [isEditModalOpen, setIsEditModalOpen] = useState(false)
  const [filter, setFilter] = useState<FilterType>('all')
  const [sortBy, setSortBy] = useState<SortType>('newest')
  const [searchQuery, setSearchQuery] = useState('')

  // ============================================================================
  // Data Fetching
  // ============================================================================

  const fetchPolicies = useCallback(async () => {
    setIsLoading(true)
    try {
      const data = await apiClient.get<Policy[]>('/api/ai/policies')
      setPolicies(data)
    } catch {
      setPolicies([])
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchPolicies()
  }, [fetchPolicies])

  // ============================================================================
  // Policy Actions
  // ============================================================================

  const handlePolicyCreate = async (policyData: { naturalLanguage: string; dsl: unknown }) => {
    try {
      await apiClient.post('/api/ai/policies', {
        name: `Policy ${new Date().toLocaleDateString()}`,
        natural_language: policyData.naturalLanguage,
        dsl: policyData.dsl,
      })
      await fetchPolicies()
      setView('list')
    } catch {
      // Error handled by apiClient
    }
  }

  const handleEditPolicy = useCallback((policy: Policy) => {
    setEditingPolicy(policy)
    setIsEditModalOpen(true)
  }, [])

  const handleCreateNew = useCallback(() => {
    setEditingPolicy(null)
    setIsEditModalOpen(true)
  }, [])

  const handleSavePolicy = useCallback(async () => {
    await fetchPolicies()
  }, [fetchPolicies])

  const togglePolicyStatus = useCallback(async (id: string, isActive: boolean) => {
    try {
      await apiClient.patch(`/api/ai/policies/${id}`, { is_active: !isActive })
      await fetchPolicies()
    } catch {
      // Error handled by apiClient
    }
  }, [fetchPolicies])

  const deletePolicy = useCallback(async (id: string) => {
    try {
      await apiClient.delete(`/api/ai/policies/${id}`)
      await fetchPolicies()
    } catch {
      // Error handled by apiClient
    }
  }, [fetchPolicies])

  // ============================================================================
  // Filtering & Sorting
  // ============================================================================

  const filteredPolicies = policies
    .filter((policy) => {
      // Apply filter
      if (filter === 'active' && !policy.is_active) return false
      if (filter === 'inactive' && policy.is_active) return false
      if (filter === 'logical' && policy.policy_type !== 'logical') return false
      if (filter === 'natural_language' && policy.policy_type !== 'natural_language') return false

      // Apply search
      if (searchQuery) {
        const query = searchQuery.toLowerCase()
        return (
          policy.name.toLowerCase().includes(query) ||
          policy.description.toLowerCase().includes(query) ||
          policy.natural_language.toLowerCase().includes(query) ||
          policy.tags.some((tag) => tag.toLowerCase().includes(query))
        )
      }

      return true
    })
    .sort((a, b) => {
      switch (sortBy) {
        case 'newest':
          return new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
        case 'oldest':
          return new Date(a.created_at).getTime() - new Date(b.created_at).getTime()
        case 'priority':
          return a.priority - b.priority
        case 'name':
          return a.name.localeCompare(b.name)
        case 'executions':
          return b.execution_count - a.execution_count
        default:
          return 0
      }
    })

  // ============================================================================
  // Stats
  // ============================================================================

  const stats = {
    total: policies.length,
    active: policies.filter((p) => p.is_active).length,
    logical: policies.filter((p) => p.policy_type === 'logical').length,
    natural: policies.filter((p) => p.policy_type === 'natural_language').length,
  }

  // ============================================================================
  // Render
  // ============================================================================

  return (
    <motion.div
      className="space-y-6"
      variants={containerVariants}
      initial="hidden"
      animate="visible"
    >
      {/* Header */}
      <motion.div variants={itemVariants} className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-display-3 font-bold tracking-tight text-brand-navy lg:text-display-2">
            AI Policies
          </h1>
          <p className="mt-1 text-lg text-muted-foreground">
            Define business rules in natural language. Supervity AI determines the best format.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant={view === 'create' ? 'default' : 'outline'}
            onClick={() => setView('create')}
          >
            <Icons.sparkles className="mr-2 h-4 w-4" />
            Quick Create
          </Button>
          <Button
            variant={view === 'list' ? 'default' : 'outline'}
            onClick={() => setView('list')}
          >
            <Icons.layers className="mr-2 h-4 w-4" />
            My Policies ({stats.total})
          </Button>
        </div>
      </motion.div>

      {/* Stats Bar */}
      <motion.div variants={itemVariants} className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="bg-white rounded-xl border border-gray-200 p-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-brand-navy/10">
              <Icons.layers className="h-5 w-5 text-brand-navy" />
            </div>
            <div>
              <p className="text-2xl font-bold text-brand-navy">{stats.total}</p>
              <p className="text-xs text-muted-foreground">Total Policies</p>
            </div>
          </div>
        </div>
        <div className="bg-white rounded-xl border border-gray-200 p-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-emerald-100">
              <Icons.check className="h-5 w-5 text-emerald-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-emerald-600">{stats.active}</p>
              <p className="text-xs text-muted-foreground">Active</p>
            </div>
          </div>
        </div>
        <div className="bg-white rounded-xl border border-gray-200 p-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-blue-100">
              <Icons.layers className="h-5 w-5 text-blue-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-blue-600">{stats.logical}</p>
              <p className="text-xs text-muted-foreground">Logical (DSL)</p>
            </div>
          </div>
        </div>
        <div className="bg-white rounded-xl border border-gray-200 p-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-purple-100">
              <Icons.brain className="h-5 w-5 text-purple-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-purple-600">{stats.natural}</p>
              <p className="text-xs text-muted-foreground">Natural Language</p>
            </div>
          </div>
        </div>
      </motion.div>

      {/* Demo Notice */}
      <motion.div variants={itemVariants} className="rounded-lg border border-blue-200 bg-blue-50 p-4">
        <div className="flex items-start gap-3">
          <Icons.info className="h-5 w-5 text-blue-600 mt-0.5" />
          <div className="flex-1">
            <p className="font-medium text-blue-900">How Policy Types Work</p>
            <p className="text-sm text-blue-700 mt-1">
              <strong>Logical (DSL):</strong> Best for clear, quantifiable rules. Converted to structured conditions and actions.
              <br />
              <strong>Natural Language:</strong> Best for complex, contextual rules. AI interprets refined instructions directly.
              <br />
              Supervity AI automatically detects the best type, but you can override it.
            </p>
          </div>
        </div>
      </motion.div>

      {/* Content */}
      {view === 'create' ? (
        <motion.div variants={itemVariants}>
          <Card className="relative overflow-hidden">
            <CardWatermark opacity={3} scale={1} />
            <CardContent className="relative z-10 p-6">
              <NaturalLanguageTab onPolicyCreate={handlePolicyCreate} />
            </CardContent>
          </Card>
        </motion.div>
      ) : (
        <motion.div variants={itemVariants} className="space-y-4">
          {/* Filters & Search */}
          <div className="flex flex-col sm:flex-row gap-4">
            {/* Search */}
            <div className="relative flex-1">
              <Icons.search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search policies..."
                className={cn(
                  'w-full pl-10 pr-4 py-2 rounded-lg border border-input',
                  'text-sm focus:outline-none focus:ring-2 focus:ring-brand-cornflower/50'
                )}
              />
            </div>

            {/* Filter */}
            <div className="flex items-center gap-2">
              <span className="text-sm text-muted-foreground">Filter:</span>
              <select
                value={filter}
                onChange={(e) => setFilter(e.target.value as FilterType)}
                className="px-3 py-2 rounded-lg border border-input text-sm focus:outline-none focus:ring-2 focus:ring-brand-cornflower/50"
              >
                <option value="all">All</option>
                <option value="active">Active Only</option>
                <option value="inactive">Inactive Only</option>
                <option value="logical">Logical (DSL)</option>
                <option value="natural_language">Natural Language</option>
              </select>
            </div>

            {/* Sort */}
            <div className="flex items-center gap-2">
              <span className="text-sm text-muted-foreground">Sort:</span>
              <select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value as SortType)}
                className="px-3 py-2 rounded-lg border border-input text-sm focus:outline-none focus:ring-2 focus:ring-brand-cornflower/50"
              >
                <option value="newest">Newest First</option>
                <option value="oldest">Oldest First</option>
                <option value="priority">Priority</option>
                <option value="name">Name</option>
                <option value="executions">Most Used</option>
              </select>
            </div>

            {/* Create Button */}
            <Button variant="gradient" onClick={handleCreateNew}>
              <Icons.plus className="mr-2 h-4 w-4" />
              New Policy
            </Button>
          </div>

          {/* Policy List */}
          {isLoading ? (
            <div className="flex items-center justify-center py-12">
              <Icons.loader className="h-8 w-8 animate-spin text-brand-cornflower" />
            </div>
          ) : filteredPolicies.length === 0 ? (
            <Card className="relative overflow-hidden">
              <CardWatermark opacity={3} scale={1} />
              <CardContent className="relative z-10 flex flex-col items-center justify-center py-16 text-center">
                <div className={cn(
                  'mb-4 flex h-16 w-16 items-center justify-center rounded-2xl',
                  'bg-gradient-to-br from-brand-cornflower/20 to-brand-purple/20'
                )}>
                  <Icons.brain className="h-8 w-8 text-brand-cornflower" strokeWidth={1.5} />
                </div>
                <h3 className="font-display text-lg font-semibold text-brand-navy">
                  {searchQuery || filter !== 'all' ? 'No matching policies' : 'No policies yet'}
                </h3>
                <p className="mt-1 max-w-sm text-sm text-muted-foreground">
                  {searchQuery || filter !== 'all'
                    ? 'Try adjusting your search or filter criteria.'
                    : 'Create your first AI policy using natural language or the structured rule builder.'}
                </p>
                <Button
                  variant="gradient"
                  className="mt-6"
                  onClick={handleCreateNew}
                >
                  <Icons.plus className="mr-2 h-4 w-4" />
                  Create Your First Policy
                </Button>
              </CardContent>
            </Card>
          ) : (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {filteredPolicies.map((policy) => (
                <motion.div
                  key={policy.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  layout
                >
                  <PolicyCard
                    policy={policy}
                    onEdit={handleEditPolicy}
                    onToggleStatus={togglePolicyStatus}
                    onDelete={deletePolicy}
                  />
                </motion.div>
              ))}
            </div>
          )}
        </motion.div>
      )}

      {/* Edit Modal */}
      <PolicyEditModal
        policy={editingPolicy}
        isOpen={isEditModalOpen}
        onClose={() => {
          setIsEditModalOpen(false)
          setEditingPolicy(null)
        }}
        onSave={handleSavePolicy}
      />
    </motion.div>
  )
}
