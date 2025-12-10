'use client'

import React, { useState, useEffect } from 'react'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { cn } from '@/lib/utils'
import { Logomark } from '@/components/brand'
import { Icons } from '@/components/ui/icons'
import { Button } from '@/components/ui/button'

// Navigation items configuration
const navItems = [
  {
    title: 'Platform',
    items: [
      { href: '/', label: 'Dashboard', icon: Icons.dashboard },
      { href: '/voice-assistant', label: 'Voice Assistant', icon: Icons.mic },
      { href: '/workbench', label: 'Workbench', icon: Icons.workbench },
    ],
  },
  {
    title: 'System',
    items: [
      { href: '/settings', label: 'Settings', icon: Icons.settings },
      { href: '/brand', label: 'Brand & Design', icon: Icons.palette },
    ],
  },
]

interface NavLinkProps {
  href: string
  icon: React.ElementType
  children: React.ReactNode
  onClick?: () => void
}

function NavLink({ href, icon: Icon, children, onClick }: NavLinkProps) {
  const pathname = usePathname()
  const isActive = pathname === href

  return (
    <Link
      href={href}
      onClick={onClick}
      className={cn(
        'flex items-center gap-3 rounded-xl px-4 py-3',
        'text-base font-medium transition-all duration-200',
        isActive
          ? 'bg-brand-navy text-white'
          : 'text-brand-muted hover:bg-black/[0.04] hover:text-brand-navy'
      )}
    >
      <Icon
        strokeWidth={1.5}
        className={cn(
          'h-5 w-5 shrink-0',
          isActive ? 'text-white' : 'text-brand-muted'
        )}
      />
      <span>{children}</span>
    </Link>
  )
}

interface MobileSidebarProps {
  isOpen: boolean
  onClose: () => void
}

export function MobileSidebar({ isOpen, onClose }: MobileSidebarProps) {
  // Close on escape key
  useEffect(() => {
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }

    if (isOpen) {
      document.addEventListener('keydown', handleEscape)
      // Prevent body scroll when open
      document.body.style.overflow = 'hidden'
    }

    return () => {
      document.removeEventListener('keydown', handleEscape)
      document.body.style.overflow = ''
    }
  }, [isOpen, onClose])

  if (!isOpen) return null

  return (
    <>
      {/* Backdrop */}
      <div
        className={cn(
          'fixed inset-0 z-modal-backdrop md:hidden',
          'bg-brand-navy/20 backdrop-blur-sm',
          'animate-fade-in'
        )}
        onClick={onClose}
        aria-hidden='true'
      />

      {/* Drawer */}
      <div
        role='dialog'
        aria-modal='true'
        aria-label='Mobile navigation'
        className={cn(
          'fixed bottom-0 left-0 top-0 z-modal md:hidden',
          'w-72 max-w-[80vw]',
          'bg-white/95 backdrop-blur-xl',
          'border-r border-black/[0.06]',
          'shadow-float-lg',
          'animate-slide-in-left'
        )}
      >
        <div className='flex h-full flex-col'>
          {/* Header */}
          <div className='flex h-20 items-center justify-between border-b border-black/[0.04] px-4'>
            <Link
              href='/'
              className='flex items-center gap-3'
              onClick={onClose}
            >
              <div className='flex h-10 w-10 items-center justify-center rounded-xl bg-brand-navy shadow-soft'>
                <Logomark variant='light' size={24} />
              </div>
              <div className='flex flex-col'>
                <span className='font-display text-lg font-bold tracking-tight text-brand-navy'>
                  Supervity
                </span>
                <span className='text-[10px] font-medium uppercase tracking-widest text-brand-muted'>
                  Command Center
                </span>
              </div>
            </Link>
            <Button
              variant='ghost'
              size='icon'
              onClick={onClose}
              className='text-brand-muted hover:text-brand-navy'
              aria-label='Close navigation'
            >
              <Icons.close className='h-5 w-5' />
            </Button>
          </div>

          {/* Navigation */}
          <nav
            className='flex-1 overflow-y-auto p-4'
            aria-label='Mobile navigation'
          >
            {navItems.map((section, sectionIndex) => (
              <div
                key={section.title}
                className={cn(sectionIndex > 0 && 'mt-6')}
              >
                <p className='mb-2 px-4 text-[10px] font-semibold uppercase tracking-widest text-brand-muted/70'>
                  {section.title}
                </p>
                <div className='space-y-1'>
                  {section.items.map((item) => (
                    <NavLink
                      key={item.href}
                      href={item.href}
                      icon={item.icon}
                      onClick={onClose}
                    >
                      {item.label}
                    </NavLink>
                  ))}
                </div>
              </div>
            ))}
          </nav>
        </div>
      </div>
    </>
  )
}

// Hook for mobile sidebar state
export function useMobileSidebar() {
  const [isOpen, setIsOpen] = useState(false)

  return {
    isOpen,
    open: () => setIsOpen(true),
    close: () => setIsOpen(false),
    toggle: () => setIsOpen((prev) => !prev),
  }
}

export default MobileSidebar
