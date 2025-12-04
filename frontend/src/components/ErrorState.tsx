import * as React from 'react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { Icons } from '@/components/ui/icons'

interface ErrorStateProps extends React.HTMLAttributes<HTMLDivElement> {
  title?: string
  message?: string
  error?: Error | string
  onRetry?: () => void
  onReport?: () => void
  showDetails?: boolean
}

export function ErrorState({
  title = "Something went wrong",
  message = "We encountered an unexpected error. Please try again.",
  error,
  onRetry,
  onReport,
  showDetails = false,
  className,
  ...props
}: ErrorStateProps) {
  const [showError, setShowError] = React.useState(false)
  const errorMessage = error instanceof Error ? error.message : error

  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center text-center",
        "py-12 px-6",
        className
      )}
      role="alert"
      {...props}
    >
      {/* Icon */}
      <div
        className={cn(
          "flex items-center justify-center",
          "h-16 w-16 rounded-2xl",
          "bg-destructive/10",
          "mb-4"
        )}
      >
        <Icons.alertCircle className="h-8 w-8 text-destructive" strokeWidth={1.5} />
      </div>

      {/* Title */}
      <h3 className="font-display text-lg font-semibold text-foreground">
        {title}
      </h3>

      {/* Message */}
      <p className="mt-2 max-w-sm text-sm text-muted-foreground">
        {message}
      </p>

      {/* Error details (expandable) */}
      {showDetails && errorMessage && (
        <div className="mt-4 w-full max-w-md">
          <button
            onClick={() => setShowError(!showError)}
            className="flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground transition-colors mx-auto"
          >
            <Icons.chevronRight
              className={cn(
                "h-3 w-3 transition-transform",
                showError && "rotate-90"
              )}
            />
            {showError ? 'Hide' : 'Show'} error details
          </button>
          
          {showError && (
            <pre
              className={cn(
                "mt-2 p-3 rounded-lg",
                "bg-muted/50 border border-border/50",
                "text-xs text-left text-muted-foreground font-mono",
                "overflow-x-auto max-h-32",
                "animate-fade-in"
              )}
            >
              {errorMessage}
            </pre>
          )}
        </div>
      )}

      {/* Actions */}
      <div className="mt-6 flex items-center gap-3">
        {onRetry && (
          <Button variant="gradient" onClick={onRetry}>
            <Icons.refresh className="h-4 w-4 mr-2" />
            Try Again
          </Button>
        )}
        {onReport && (
          <Button variant="outline" onClick={onReport}>
            Report Issue
          </Button>
        )}
      </div>
    </div>
  )
}

// Wrapper component for error boundaries
interface ErrorBoundaryFallbackProps {
  error: Error
  resetErrorBoundary: () => void
}

export function ErrorBoundaryFallback({
  error,
  resetErrorBoundary,
}: ErrorBoundaryFallbackProps) {
  return (
    <ErrorState
      title="Application Error"
      message="An error occurred in the application. You can try reloading the page."
      error={error}
      showDetails={process.env.NODE_ENV === 'development'}
      onRetry={resetErrorBoundary}
    />
  )
}

export default ErrorState

