type TokenPair = { access: string; refresh?: string }
type TokenStorage = Pick<Storage, 'getItem' | 'setItem' | 'removeItem'>

export function createRefreshCoordinator(
  storage: TokenStorage,
  accessKey: string,
  refreshKey: string,
  requestRefresh: (refresh: string) => Promise<TokenPair>,
) {
  let inFlight: Promise<void> | null = null
  return function refreshSession(): Promise<void> {
    if (inFlight) return inFlight
    const refresh = storage.getItem(refreshKey)
    if (!refresh) {
      storage.removeItem(accessKey)
      return Promise.reject(new Error('Your session has expired. Please sign in again.'))
    }
    inFlight = (async () => {
      try {
        const tokens = await requestRefresh(refresh)
        if (storage.getItem(refreshKey) !== refresh) throw new Error('Your session has changed. Please sign in again.')
        storage.setItem(accessKey, tokens.access)
        if (tokens.refresh) storage.setItem(refreshKey, tokens.refresh)
      } catch (error) {
        if (storage.getItem(refreshKey) === refresh) {
          storage.removeItem(accessKey)
          storage.removeItem(refreshKey)
        }
        throw error
      }
    })().finally(() => { inFlight = null })
    return inFlight
  }
}
