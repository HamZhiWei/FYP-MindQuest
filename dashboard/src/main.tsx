import { StrictMode } from "react"
import { createRoot } from "react-dom/client"
import App from "./App.tsx"
import "./index.css"
import keycloak, { logout } from "./keycloak"

const RETURN_PATH = "dashboard-path"

function isAuthCallback() {
  const { search, hash } = window.location
  return (
    search.includes("code=") ||
    search.includes("state=") ||
    hash.includes("code=") ||
    hash.includes("state=")
  )
}

function rememberPath() {
  const { pathname } = window.location
  if (isAuthCallback() || pathname === "/" || pathname === "") return
  sessionStorage.setItem(RETURN_PATH, pathname)
}

function normalizePostLoginUrl() {
  const { pathname } = window.location
  const saved = sessionStorage.getItem(RETURN_PATH)
  sessionStorage.removeItem(RETURN_PATH)
  const returning = isAuthCallback() || pathname === "/" || pathname === ""
  if (!returning) return
  const next = saved && saved.startsWith("/") && !saved.startsWith("//") ? saved : "/overview"
  window.history.replaceState(null, "", next)
}

rememberPath()

const root = document.getElementById("root")

keycloak
  .init({
    onLoad: "login-required",
    pkceMethod: "S256",
    checkLoginIframe: false,
    silentCheckSsoFallback: false,
    scope: "openid",
    redirectUri: `${window.location.origin}/`,
  })
  .then((authenticated) => {
    if (!root) return
    if (!authenticated) {
      void keycloak.login()
      return
    }

    normalizePostLoginUrl()
    window.setInterval(() => {
      keycloak.updateToken(60).catch(() => {
        void logout()
      })
    }, 60_000)

    createRoot(root).render(
      <StrictMode>
        <App />
      </StrictMode>,
    )
  })
  .catch((err) => {
    console.error("Keycloak initialisation failed", err)
    if (root) {
      root.textContent =
        "Keycloak sign-in failed. Start Keycloak and allow this site as a redirect for the dashboard-app client."
    }
  })
