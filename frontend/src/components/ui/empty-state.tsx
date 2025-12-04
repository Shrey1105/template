import * as React from 'react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { Icons } from '@/components/ui/icons'

type EmptyStateVariant = 'default' | 'no-data' | 'no-results' | 'error' | 'coming-soon'

interface EmptyStateProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: EmptyStateVariant
  icon?: React.ElementType
  title: string
  description?: string
  action?: {
    label: string
    onClick: () => void
  }
  secondaryAction?: {
    label: string
    onClick: () => void
  }
}

const variantConfig: Record<EmptyStateVariant, { icon: React.ElementType; iconColor: string }> = {
  default: { icon: Icons.inbox, iconColor: 'text-brand-muted' },
  'no-data': { icon: Icons.folder, iconColor: 'text-brand-muted' },
  'no-results': { icon: Icons.search, iconColor: 'text-brand-muted' },
  error: { icon: Icons.alertCircle, iconColor: 'text-destructive' },
  'coming-soon': { icon: Icons.sparkles, iconColor: 'text-brand-cornflower' },
}

export function EmptyState({
  variant = 'default',
  icon: CustomIcon,
  title,
  description,
  action,
  secondaryAction,
  className,
  ...props
}: EmptyStateProps) {
  const config = variantConfig[variant]
  const Icon = CustomIcon || config.icon

  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center text-center",
        "py-12 px-6",
        className
      )}
      {...props}
    >
      {/* Icon container */}
      <div
        className={cn(
          "flex items-center justify-center",
          "h-16 w-16 rounded-2xl",
          "bg-muted/50",
          "mb-4"
        )}
      >
        <Icon className={cn("h-8 w-8", config.iconColor)} strokeWidth={1.5} />
      </div>

      {/* Title */}
      <h3 className="font-display text-lg font-semibold text-foreground">
        {title}
      </h3>

      {/* Description */}
      {description && (
        <p className="mt-2 max-w-sm text-sm text-muted-foreground">
          {description}
        </p>
      )}

      {/* Actions */}
      {(action || secondaryAction) && (
        <div className="mt-6 flex items-center gap-3">
          {action && (
            <Button variant="gradient" onClick={action.onClick}>
              {action.label}
            </Button>
          )}
          {secondaryAction && (
            <Button variant="outline" onClick={secondaryAction.onClick}>
              {secondaryAction.label}
            </Button>
          )}
        </div>
      )}
    </div>
  )
}

// Pre-configured empty states for common use cases

export function NoDataState({
  title = "No data yet",
  description = "Start by creating your first item.",
  ...props
}: Partial<EmptyStateProps>) {
  return (
    <EmptyState
      variant="no-data"
      title={title}
      description={description}
      {...props}
    />
  )
}

export function NoResultsState({
  title = "No results found",
  description = "Try adjusting your search or filters.",
  ...props
}: Partial<EmptyStateProps>) {
  return (
    <EmptyState
      variant="no-results"
      title={title}
      description={description}
      {...props}
    />
  )
}

export function ComingSoonState({
  title = "Coming Soon",
  description = "This feature is under development.",
  ...props
}: Partial<EmptyStateProps>) {
  return (
    <EmptyState
      variant="coming-soon"
      title={title}
      description={description}
      {...props}
    />
  )
}

export default EmptyState

