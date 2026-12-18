// The visitor's API key per engine. sessionStorage only: it goes away with the tab and is never sent anywhere
// except in the X-Provider-Key header of a chat request.
const key = (provider: string) => `csm-copilot:key:${provider}`

export function getKey(provider: string): string | null {
  try {
    return sessionStorage.getItem(key(provider))
  } catch {
    return null
  }
}

export function setKey(provider: string, value: string): void {
  try {
    sessionStorage.setItem(key(provider), value.trim())
  } catch {
    /* storage blocked: the key lasts only as long as this page */
  }
}

export function forgetKey(provider: string): void {
  try {
    sessionStorage.removeItem(key(provider))
  } catch {
    /* nothing stored */
  }
}

export const lastFour = (k: string) => `…${k.slice(-4)}`
