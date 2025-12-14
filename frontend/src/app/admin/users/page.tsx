'use client'

import { useEffect, useState } from 'react'
import { useSession } from 'next-auth/react'
import { useRouter } from 'next/navigation'
import { motion, AnimatePresence } from 'framer-motion'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { CardWatermark } from '@/components/ui/card-watermark'
import { Button } from '@/components/ui/button'
import { Icons } from '@/components/ui/icons'
import { apiClient } from '@/lib/api-client'

interface User {
  id: string
  email: string
  firstName: string | null
  lastName: string | null
  enabled: boolean
  emailVerified: boolean
  createdTimestamp: number | null
  roles: string[]
  status: 'pending' | 'active' | 'admin' | 'inactive' | 'unknown'
}

type FilterStatus = 'all' | 'pending' | 'active' | 'admin'

export default function AdminUsersPage() {
  const { data: session, status: sessionStatus } = useSession()
  const router = useRouter()
  const [users, setUsers] = useState<User[]>([])
  const [filteredUsers, setFilteredUsers] = useState<User[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [filter, setFilter] = useState<FilterStatus>('all')
  const [actionLoading, setActionLoading] = useState<string | null>(null)
  const [searchQuery, setSearchQuery] = useState('')

  // Check if user is admin
  const isAdmin = session?.roles?.includes('admin')

  useEffect(() => {
    if (sessionStatus === 'loading') return

    if (sessionStatus === 'unauthenticated') {
      router.push('/auth/signin')
      return
    }

    if (!isAdmin) {
      router.push('/')
      return
    }

    fetchUsers()
  }, [sessionStatus, isAdmin, router])

  useEffect(() => {
    let result = users

    // Apply status filter
    if (filter !== 'all') {
      result = result.filter((user) => user.status === filter)
    }

    // Apply search filter
    if (searchQuery.trim()) {
      const query = searchQuery.toLowerCase()
      result = result.filter(
        (user) =>
          user.email.toLowerCase().includes(query) ||
          (user.firstName && user.firstName.toLowerCase().includes(query)) ||
          (user.lastName && user.lastName.toLowerCase().includes(query))
      )
    }

    setFilteredUsers(result)
  }, [users, filter, searchQuery])

  const fetchUsers = async () => {
    setIsLoading(true)
    setError(null)
    try {
      const data = await apiClient.get<User[]>('/api/admin/users')
      setUsers(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load users')
    } finally {
      setIsLoading(false)
    }
  }

  const handleApprove = async (userId: string) => {
    setActionLoading(userId)
    try {
      await apiClient.post(`/api/admin/users/${userId}/approve`)
      // Update local state
      setUsers((prev) =>
        prev.map((user) =>
          user.id === userId
            ? { ...user, status: 'active' as const, roles: [...user.roles.filter((r) => r !== 'pending'), 'user'] }
            : user
        )
      )
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to approve user')
    } finally {
      setActionLoading(null)
    }
  }

  const handleReject = async (userId: string) => {
    if (!window.confirm('Are you sure you want to reject this user? Their account will be disabled.')) {
      return
    }
    setActionLoading(userId)
    try {
      await apiClient.post(`/api/admin/users/${userId}/reject`)
      // Update local state
      setUsers((prev) =>
        prev.map((user) =>
          user.id === userId ? { ...user, status: 'inactive' as const, enabled: false } : user
        )
      )
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to reject user')
    } finally {
      setActionLoading(null)
    }
  }

  const getStatusBadge = (status: User['status'], enabled: boolean) => {
    if (!enabled) {
      return (
        <span className='inline-flex items-center rounded-full bg-gray-100 px-2.5 py-0.5 text-xs font-medium text-gray-600'>
          Disabled
        </span>
      )
    }
    switch (status) {
      case 'pending':
        return (
          <span className='inline-flex items-center rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-medium text-amber-700'>
            <Icons.clock className='mr-1 h-3 w-3' />
            Pending
          </span>
        )
      case 'active':
        return (
          <span className='inline-flex items-center rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-medium text-emerald-700'>
            <Icons.checkCircle className='mr-1 h-3 w-3' />
            Active
          </span>
        )
      case 'admin':
        return (
          <span className='inline-flex items-center rounded-full bg-purple-100 px-2.5 py-0.5 text-xs font-medium text-purple-700'>
            <Icons.zap className='mr-1 h-3 w-3' />
            Admin
          </span>
        )
      default:
        return (
          <span className='inline-flex items-center rounded-full bg-gray-100 px-2.5 py-0.5 text-xs font-medium text-gray-600'>
            {status}
          </span>
        )
    }
  }

  const formatDate = (timestamp: number | null) => {
    if (!timestamp) return '-'
    return new Date(timestamp).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    })
  }

  const pendingCount = users.filter((u) => u.status === 'pending').length

  if (sessionStatus === 'loading' || (sessionStatus === 'authenticated' && !isAdmin)) {
    return (
      <div className='flex h-full items-center justify-center'>
        <div className='h-8 w-8 animate-spin rounded-full border-4 border-brand-navy border-t-transparent' />
      </div>
    )
  }

  return (
    <div className='space-y-6'>
      {/* Header */}
      <div className='flex items-center justify-between'>
        <div>
          <h1 className='text-display-4 font-bold text-brand-navy'>User Management</h1>
          <p className='text-muted-foreground'>
            Manage user registrations and access approvals
          </p>
        </div>
        <Button onClick={fetchUsers} variant='outline' size='sm' disabled={isLoading}>
          <Icons.refresh className={`mr-2 h-4 w-4 ${isLoading ? 'animate-spin' : ''}`} />
          Refresh
        </Button>
      </div>

      {/* Stats Cards */}
      <div className='grid gap-4 md:grid-cols-4'>
        <Card className='relative overflow-hidden'>
          <CardWatermark opacity={2} scale={0.5} />
          <CardContent className='relative z-10 p-4'>
            <div className='flex items-center justify-between'>
              <div>
                <p className='text-sm text-muted-foreground'>Total Users</p>
                <p className='text-2xl font-bold text-brand-navy'>{users.length}</p>
              </div>
              <Icons.users className='h-8 w-8 text-brand-cornflower opacity-50' />
            </div>
          </CardContent>
        </Card>
        <Card className='relative overflow-hidden'>
          <CardWatermark opacity={2} scale={0.5} />
          <CardContent className='relative z-10 p-4'>
            <div className='flex items-center justify-between'>
              <div>
                <p className='text-sm text-muted-foreground'>Pending Approval</p>
                <p className='text-2xl font-bold text-amber-600'>{pendingCount}</p>
              </div>
              <Icons.clock className='h-8 w-8 text-amber-500 opacity-50' />
            </div>
          </CardContent>
        </Card>
        <Card className='relative overflow-hidden'>
          <CardWatermark opacity={2} scale={0.5} />
          <CardContent className='relative z-10 p-4'>
            <div className='flex items-center justify-between'>
              <div>
                <p className='text-sm text-muted-foreground'>Active Users</p>
                <p className='text-2xl font-bold text-emerald-600'>
                  {users.filter((u) => u.status === 'active').length}
                </p>
              </div>
              <Icons.checkCircle className='h-8 w-8 text-emerald-500 opacity-50' />
            </div>
          </CardContent>
        </Card>
        <Card className='relative overflow-hidden'>
          <CardWatermark opacity={2} scale={0.5} />
          <CardContent className='relative z-10 p-4'>
            <div className='flex items-center justify-between'>
              <div>
                <p className='text-sm text-muted-foreground'>Admins</p>
                <p className='text-2xl font-bold text-purple-600'>
                  {users.filter((u) => u.status === 'admin').length}
                </p>
              </div>
              <Icons.zap className='h-8 w-8 text-purple-500 opacity-50' />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Filters & Search */}
      <Card className='relative overflow-hidden'>
        <CardWatermark opacity={2} scale={0.8} />
        <CardContent className='relative z-10 p-4'>
          <div className='flex flex-col gap-4 md:flex-row md:items-center md:justify-between'>
            {/* Search */}
            <div className='relative flex-1 max-w-md'>
              <Icons.search className='absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground' />
              <input
                type='text'
                placeholder='Search by name or email...'
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className='w-full rounded-lg border border-gray-200 bg-white py-2 pl-10 pr-4 text-sm focus:outline-none focus:ring-2 focus:ring-brand-cornflower'
              />
            </div>

            {/* Filter Tabs */}
            <div className='flex gap-2'>
              {(['all', 'pending', 'active', 'admin'] as FilterStatus[]).map((status) => (
                <Button
                  key={status}
                  variant={filter === status ? 'default' : 'outline'}
                  size='sm'
                  onClick={() => setFilter(status)}
                  className='capitalize'
                >
                  {status}
                  {status === 'pending' && pendingCount > 0 && (
                    <span className='ml-1.5 rounded-full bg-amber-500 px-1.5 py-0.5 text-xs text-white'>
                      {pendingCount}
                    </span>
                  )}
                </Button>
              ))}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Error Message */}
      {error && (
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className='rounded-lg border border-red-200 bg-red-50 p-4 text-red-700'
        >
          <div className='flex items-center gap-2'>
            <Icons.alertCircle className='h-5 w-5' />
            <p>{error}</p>
            <Button
              variant='ghost'
              size='sm'
              onClick={() => setError(null)}
              className='ml-auto'
            >
              <Icons.close className='h-4 w-4' />
            </Button>
          </div>
        </motion.div>
      )}

      {/* Users Table */}
      <Card className='relative overflow-hidden'>
        <CardWatermark opacity={2} scale={1} />
        <CardHeader className='relative z-10'>
          <CardTitle className='text-lg font-semibold text-brand-navy'>
            {filter === 'all' ? 'All Users' : `${filter.charAt(0).toUpperCase() + filter.slice(1)} Users`}
          </CardTitle>
        </CardHeader>
        <CardContent className='relative z-10 p-0'>
          {isLoading ? (
            <div className='flex h-48 items-center justify-center'>
              <div className='h-8 w-8 animate-spin rounded-full border-4 border-brand-navy border-t-transparent' />
            </div>
          ) : filteredUsers.length === 0 ? (
            <div className='flex h-48 flex-col items-center justify-center text-muted-foreground'>
              <Icons.users className='mb-2 h-10 w-10 opacity-50' />
              <p>No users found</p>
            </div>
          ) : (
            <div className='overflow-x-auto'>
              <table className='w-full'>
                <thead className='border-b bg-gray-50/50'>
                  <tr>
                    <th className='px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500'>
                      User
                    </th>
                    <th className='px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500'>
                      Status
                    </th>
                    <th className='px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500'>
                      Email Verified
                    </th>
                    <th className='px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500'>
                      Registered
                    </th>
                    <th className='px-6 py-3 text-right text-xs font-medium uppercase tracking-wider text-gray-500'>
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody className='divide-y divide-gray-100'>
                  <AnimatePresence>
                    {filteredUsers.map((user) => (
                      <motion.tr
                        key={user.id}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        className='hover:bg-gray-50/50 transition-colors'
                      >
                        <td className='whitespace-nowrap px-6 py-4'>
                          <div className='flex items-center gap-3'>
                            <div className='flex h-10 w-10 items-center justify-center rounded-full bg-brand-navy text-white'>
                              {user.firstName?.[0] || user.email[0].toUpperCase()}
                            </div>
                            <div>
                              <p className='font-medium text-gray-900'>
                                {user.firstName && user.lastName
                                  ? `${user.firstName} ${user.lastName}`
                                  : user.email.split('@')[0]}
                              </p>
                              <p className='text-sm text-muted-foreground'>{user.email}</p>
                            </div>
                          </div>
                        </td>
                        <td className='whitespace-nowrap px-6 py-4'>
                          {getStatusBadge(user.status, user.enabled)}
                        </td>
                        <td className='whitespace-nowrap px-6 py-4'>
                          {user.emailVerified ? (
                            <span className='inline-flex items-center text-sm text-emerald-600'>
                              <Icons.checkCircle className='mr-1 h-4 w-4' />
                              Verified
                            </span>
                          ) : (
                            <span className='inline-flex items-center text-sm text-gray-500'>
                              <Icons.alertCircle className='mr-1 h-4 w-4' />
                              Pending
                            </span>
                          )}
                        </td>
                        <td className='whitespace-nowrap px-6 py-4 text-sm text-gray-600'>
                          {formatDate(user.createdTimestamp)}
                        </td>
                        <td className='whitespace-nowrap px-6 py-4 text-right'>
                          {user.status === 'pending' && user.enabled && (
                            <div className='flex justify-end gap-2'>
                              <Button
                                size='sm'
                                variant='default'
                                onClick={() => handleApprove(user.id)}
                                disabled={actionLoading === user.id}
                                className='bg-emerald-600 hover:bg-emerald-700'
                              >
                                {actionLoading === user.id ? (
                                  <Icons.loader className='h-4 w-4 animate-spin' />
                                ) : (
                                  <>
                                    <Icons.check className='mr-1 h-4 w-4' />
                                    Approve
                                  </>
                                )}
                              </Button>
                              <Button
                                size='sm'
                                variant='outline'
                                onClick={() => handleReject(user.id)}
                                disabled={actionLoading === user.id}
                                className='border-red-200 text-red-600 hover:bg-red-50'
                              >
                                <Icons.close className='mr-1 h-4 w-4' />
                                Reject
                              </Button>
                            </div>
                          )}
                        </td>
                      </motion.tr>
                    ))}
                  </AnimatePresence>
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

