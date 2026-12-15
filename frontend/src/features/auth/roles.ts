export type PublicRole = 'veteran' | 'recruiter' | 'consultant'
export type Role = PublicRole | 'admin'

export function dashboardForRole(role: string): string {
  switch (role) {
    case 'veteran': return '/dashboard'
    case 'recruiter': return '/recruiter/dashboard'
    case 'consultant': return '/consultant/dashboard'
    case 'admin': return '/admin/dashboard'
    default: return '/account'
  }
}
