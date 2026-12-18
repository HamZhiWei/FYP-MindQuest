import { useLocation } from "react-router-dom"
import { logout, staffName } from "@/keycloak"
import { Button } from "@/components/ui/button"
import { Separator } from "@/components/ui/separator"
import { SidebarTrigger } from "@/components/ui/sidebar"
import { findNavItem } from "@/components/layout/nav"

export function Navbar() {
  const { pathname } = useLocation()
  const current = findNavItem(pathname)

  return (
    <header className="sticky top-0 z-20 flex h-14 shrink-0 items-center gap-2 border-b bg-background px-4">
      <SidebarTrigger />
      <Separator orientation="vertical" className="data-vertical:h-4 data-vertical:self-center" />
      <div className="min-w-0">
        <p className="truncate text-sm font-medium">
          {current?.title ?? "Dashboard"}
        </p>
        {current ? (
          <p className="truncate text-xs text-muted-foreground">
            {current.description}
          </p>
        ) : null}
      </div>
      <div className="ml-auto flex items-center gap-3">
        <span className="truncate text-sm text-muted-foreground">{staffName()}</span>
        <Button type="button" variant="outline" size="sm" onClick={() => void logout()}>
          Sign out
        </Button>
      </div>
    </header>
  )
}
