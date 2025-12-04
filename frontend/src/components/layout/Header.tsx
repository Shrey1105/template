'use client'

import React, { useState, useEffect } from 'react'
import { useSession } from 'next-auth/react'
import { usePathname } from 'next/navigation'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { Avatar } from '@/components/ui/avatar'
import { Icons } from '@/components/ui/icons'

// Breadcrumb helper
function getBreadcrumbs(pathname: string): { label: string; href: string }[] {
  const segments = pathname.split('/').filter(Boolean)
  
  if (segments.length === 0) {
    return [{ label: 'Dashboard', href: '/' }]
  }
  
  const breadcrumbs = [{ label: 'Dashboard', href: '/' }]
  
  let currentPath = ''
  segments.forEach((segment) => {
    currentPath += `/${segment}`
    const label = segment.charAt(0).toUpperCase() + segment.slice(1).replace(/-/g, ' ')
    breadcrumbs.push({ label, href: currentPath })
  })
  
  return breadcrumbs
}

// Search input component
function SearchInput({ onOpenCommandPalette }: { onOpenCommandPalette?: () => void }) {
  return (
    <button
      onClick={onOpenCommandPalette}
      className={cn(
        "group flex items-center gap-2 h-9 w-64 px-3",
        "rounded-full border border-border/50 bg-white/50",
        "text-sm text-muted-foreground",
        "transition-all duration-300 ease-out",
        "hover:border-brand-cornflower/40 hover:bg-white/90 hover:shadow-sm",
        "hover:w-72",
        "focus:outline-none focus:ring-2 focus:ring-brand-cornflower/50"
      )}
    >
      <Icons.search className="h-4 w-4 transition-transform duration-200 group-hover:scale-110" strokeWidth={1.5} />
      <span className="flex-1 text-left">Search...</span>
      <kbd className={cn(
        "hidden sm:inline-flex h-5 items-center gap-1 rounded px-1.5",
        "text-[10px] font-medium",
        "border border-border/50 bg-muted/50 text-muted-foreground",
        "transition-all duration-200",
        "group-hover:border-brand-cornflower/30 group-hover:bg-brand-cornflower/10 group-hover:text-brand-navy"
      )}>
        <Icons.command className="h-3 w-3" />K
      </kbd>
    </button>
  )
}

// Notification bell with badge
function NotificationBell() {
  const [unreadCount] = useState(3) // This would come from a real notification system
  
  return (
    <Button
      variant="ghost"
      size="icon"
      className="relative rounded-full text-muted-foreground hover:text-foreground"
    >
      <Icons.bell className="h-5 w-5" strokeWidth={1.5} />
      {unreadCount > 0 && (
        <span className={cn(
          "absolute -right-0.5 -top-0.5",
          "flex h-4 min-w-4 items-center justify-center",
          "rounded-full bg-destructive px-1",
          "text-[10px] font-semibold text-white",
          "animate-badge-bounce"
        )}>
          {unreadCount > 9 ? '9+' : unreadCount}
        </span>
      )}
    </Button>
  )
}

// User menu
function UserMenu() {
  const { data: session } = useSession()
  
  if (!session?.user) return null

  return (
    <div className="flex items-center gap-3">
      {/* User info - hidden on smaller screens */}
      <div className="hidden lg:flex flex-col text-right">
        <span className="text-sm font-medium text-foreground">
          {session.user.name}
        </span>
        <span className="text-xs text-muted-foreground">
          {session.user.email}
        </span>
      </div>
      
      {/* Avatar with dropdown trigger */}
      <button
        className="group flex items-center gap-1 rounded-full focus:outline-none focus:ring-2 focus:ring-brand-cornflower/50 focus:ring-offset-2"
      >
        <Avatar 
          src={session.user.image}
          fallback={session.user.name || session.user.email || '?'}
          size="md"
          showRing
        />
        <Icons.chevronDown className="h-4 w-4 text-muted-foreground transition-transform group-hover:translate-y-0.5" />
      </button>
    </div>
  )
}

// Theme toggle with smooth icon transition
function ThemeToggle() {
  const [mounted, setMounted] = useState(false)
  const [isDark, setIsDark] = useState(false)
  const [isAnimating, setIsAnimating] = useState(false)
  
  // Avoid hydration mismatch
  useEffect(() => {
    setMounted(true)
    setIsDark(document.documentElement.classList.contains('dark'))
  }, [])
  
  const toggleTheme = () => {
    setIsAnimating(true)
    setTimeout(() => {
      const newIsDark = !isDark
      setIsDark(newIsDark)
      document.documentElement.classList.remove('light', 'dark')
      document.documentElement.classList.add(newIsDark ? 'dark' : 'light')
      localStorage.setItem('theme', newIsDark ? 'dark' : 'light')
      setTimeout(() => setIsAnimating(false), 150)
    }, 150)
  }
  
  if (!mounted) {
    return (
      <Button
        variant="ghost"
        size="icon"
        className="rounded-full text-muted-foreground"
        disabled
      >
        <Icons.sun className="h-5 w-5" strokeWidth={1.5} />
      </Button>
    )
  }
  
  return (
    <Button
      variant="ghost"
      size="icon"
      onClick={toggleTheme}
      className="rounded-full text-muted-foreground hover:text-foreground hover:bg-brand-cornflower/10 transition-all duration-200"
      title={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
      aria-label={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
    >
      <span className={cn(
        "transition-all duration-300",
        isAnimating ? "scale-0 rotate-90 opacity-0" : "scale-100 rotate-0 opacity-100"
      )}>
        {isDark ? (
          <Icons.sun className="h-5 w-5" strokeWidth={1.5} />
        ) : (
          <Icons.moon className="h-5 w-5" strokeWidth={1.5} />
        )}
      </span>
    </Button>
  )
}

interface HeaderProps {
  onOpenMobileMenu?: () => void
}

export function Header({ onOpenMobileMenu }: HeaderProps) {
  const pathname = usePathname()
  const breadcrumbs = getBreadcrumbs(pathname)

  return (
    <header
      role="banner"
      className={cn(
        // Floating pill positioning
        "fixed top-4 right-4 z-sticky",
        // Adjust left position based on sidebar (hidden on mobile)
        "left-4 md:left-[calc(16rem+1rem)]",
        // Glass pill styling
        "rounded-2xl bg-white/70 backdrop-blur-xl",
        "border border-white/60 ring-1 ring-black/[0.03]",
        "shadow-float",
        // Dark mode
        "dark:bg-brand-navy/70 dark:border-white/10",
        // Layout
        "flex items-center justify-between",
        "h-14 px-4 lg:px-6"
      )}
    >
      {/* Left: Mobile menu + Breadcrumb */}
      <div className="flex items-center gap-2">
        {/* Mobile menu button */}
        <Button
          variant="ghost"
          size="icon-sm"
          onClick={onOpenMobileMenu}
          className="md:hidden text-muted-foreground hover:text-foreground -ml-1"
          aria-label="Open navigation menu"
        >
          <Icons.menu className="h-5 w-5" strokeWidth={1.5} />
        </Button>
        
        <Icons.home className="hidden md:block h-4 w-4 text-muted-foreground" strokeWidth={1.5} />
        <nav aria-label="Breadcrumb" className="hidden sm:flex items-center gap-1 text-sm">
          {breadcrumbs.map((crumb, index) => (
            <React.Fragment key={crumb.href}>
              {index > 0 && (
                <Icons.chevronRight className="h-4 w-4 text-muted-foreground/50" aria-hidden="true" />
              )}
              <span
                className={cn(
                  index === breadcrumbs.length - 1
                    ? "font-medium text-foreground"
                    : "text-muted-foreground hover:text-foreground cursor-pointer"
                )}
                aria-current={index === breadcrumbs.length - 1 ? "page" : undefined}
              >
                {crumb.label}
              </span>
            </React.Fragment>
          ))}
        </nav>
        {/* Mobile: Just show current page */}
        <span className="sm:hidden font-medium text-foreground text-sm">
          {breadcrumbs[breadcrumbs.length - 1].label}
        </span>
      </div>

      {/* Right: Actions */}
      <div className="flex items-center gap-1 sm:gap-2">
        {/* Search */}
        <div className="hidden lg:block">
          <SearchInput />
        </div>
        
        {/* Mobile/tablet search button */}
        <Button
          variant="ghost"
          size="icon-sm"
          className="lg:hidden text-muted-foreground hover:text-foreground"
          aria-label="Search"
        >
          <Icons.search className="h-5 w-5" strokeWidth={1.5} />
        </Button>
        
        {/* Theme toggle */}
        <ThemeToggle />
        
        {/* Notifications */}
        <NotificationBell />
        
        {/* Divider */}
        <div className="hidden lg:block h-6 w-px bg-border/60 mx-1" />
        
        {/* User menu */}
        <UserMenu />
      </div>
    </header>
  )
}
