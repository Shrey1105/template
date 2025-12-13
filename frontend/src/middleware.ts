// frontend/src/middleware.ts
import { withAuth } from 'next-auth/middleware'
import { NextResponse } from 'next/server'

const isAuthDebug = process.env.SUPERVITY_AUTH_DEBUG === 'true'

function log(message: string, data?: object) {
  if (isAuthDebug) {
    console.log(
      `[AUTH_DEBUG | Middleware] ${new Date().toISOString()}: ${message}`,
      data || ''
    )
  }
}

export default withAuth(
  function middleware(req) {
    const token = req.nextauth.token
    log(`Running for path: ${req.nextUrl.pathname}`)

    // Check if token has a refresh error
    if (token?.error === 'RefreshAccessTokenError') {
      log('🔴 Token refresh error detected. Redirecting to sign-in.')

      // Clear the session and redirect to custom sign in page
      const signInUrl = new URL('/auth/signin', req.url)
      signInUrl.searchParams.set('callbackUrl', req.url)

      return NextResponse.redirect(signInUrl)
    }

    // Token is valid, continue
    return NextResponse.next()
  },
  {
    callbacks: {
      authorized: ({ token, req }) => {
        // If there's no token at all, not authorized
        if (!token) {
          log(
            `No token found for path: ${req.nextUrl.pathname}. Redirecting to sign-in.`
          )
          return false
        }

        // If token has refresh error, we'll handle redirect in middleware function above
        // but still return true here to let middleware run
        if (token.error === 'RefreshAccessTokenError') {
          log(`Token has refresh error for path: ${req.nextUrl.pathname}`)
          return true // Let middleware handle the redirect
        }

        log(
          `Authorization check for path: ${req.nextUrl.pathname}. User is authorized.`
        )
        return true
      },
    },
  }
)

export const config = {
  matcher: [
    // Exclude: api/auth routes, auth pages, static files, and images
    '/((?!api/auth|auth/|_next/static|_next/image|favicon.ico|.*\\.svg|.*\\.png|.*\\.ico).*)',
  ],
}
