'use client'

import './globals.css'
import { useState } from 'react'
import { Providers } from './providers'
import { Header } from '@/components/layout/Header'
import { Sidebar } from '@/components/layout/Sidebar'
import { MobileSidebar } from '@/components/layout/MobileSidebar'
import { VisualPattern } from '@/components/brand'
import { SkipLink } from '@/components/ui/skip-link'
import { Funnel_Display, Geologica } from 'next/font/google'
import { cn } from '@/lib/utils'

// Configure Funnel Display (Primary / Headings)
const funnel = Funnel_Display({
  subsets: ['latin'],
  variable: '--font-funnel',
  display: 'swap',
})

// Configure Geologica (Secondary / Body)
const geologica = Geologica({
  subsets: ['latin'],
  variable: '--font-geologica',
  display: 'swap',
})

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  return (
    <html lang="en" className="light" suppressHydrationWarning>
      <head>
        <title>AI Command Center | Supervity</title>
        <meta name="description" content="Where Intelligence Meets Human" />
      </head>
      <body
        className={cn(
          'min-h-screen font-sans antialiased',
          'bg-background text-foreground',
          funnel.variable,
          geologica.variable
        )}
      >
        <Providers>
          {/* Skip link for keyboard navigation */}
          <SkipLink />
          
          {/* Ambient visual pattern */}
          <VisualPattern variant="subtle" />
          
          {/* Desktop Sidebar */}
          <Sidebar />
          
          {/* Mobile Sidebar */}
          <MobileSidebar 
            isOpen={mobileMenuOpen} 
            onClose={() => setMobileMenuOpen(false)} 
          />
          
          {/* Main content area */}
          <div
            className={cn(
              "min-h-screen",
              // Offset for fixed sidebar (16rem = 256px) - only on desktop
              "md:pl-64",
              // Transition for sidebar collapse
              "transition-all duration-300"
            )}
          >
            {/* Floating Header */}
            <Header onOpenMobileMenu={() => setMobileMenuOpen(true)} />
            
            {/* Main content with landmark role */}
            <main
              id="main-content"
              role="main"
              aria-label="Main content"
              className={cn(
                "flex flex-col",
                // Account for floating header (h-14 + top-4 + gap)
                "pt-24",
                // Padding
                "px-4 pb-8 lg:px-8",
                // Min height for full viewport
                "min-h-screen"
              )}
              tabIndex={-1}
            >
              {children}
            </main>
          </div>
        </Providers>
      </body>
    </html>
  )
}
