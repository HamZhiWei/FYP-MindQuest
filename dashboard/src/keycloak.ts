import Keycloak from "keycloak-js"

const keycloak = new Keycloak({
  url: import.meta.env.VITE_KEYCLOAK_URL ?? "http://localhost:8180",
  realm: import.meta.env.VITE_KEYCLOAK_REALM ?? "mindquest",
  clientId: import.meta.env.VITE_KEYCLOAK_CLIENT_ID ?? "dashboard-app",
})

export const STUDY_PERIOD_PROMPT = "study-period-prompted"

export function staffName() {
  const parsed = keycloak.tokenParsed as { preferred_username?: string; name?: string } | undefined
  return parsed?.preferred_username || parsed?.name || "Staff"
}

export async function logout() {
  sessionStorage.removeItem(STUDY_PERIOD_PROMPT)
  const redirectUri = window.location.origin
  if (!keycloak.authenticated) {
    window.location.replace(redirectUri)
    return
  }
  try {
    await keycloak.logout({ redirectUri })
  } catch (err) {
    console.error("Keycloak logout failed", err)
    keycloak.clearToken()
    window.location.replace(redirectUri)
  }
}

export default keycloak
