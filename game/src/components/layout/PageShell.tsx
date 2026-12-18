import type { ReactNode } from 'react';

interface PageShellProps {
  children: ReactNode;
  className?: string;
  /** Shown in the fixed top nav bar */
  title?: string;
  /** Optional line under the title in the nav */
  subtitle?: string;
  maxWidth?: 'sm' | 'md' | 'lg' | 'xl' | 'full';
  /** `center` = classic pre-game pages; `fill` = full-viewport templates (dialogue) */
  layout?: 'center' | 'fill';
}

const MAX_WIDTH = {
  sm: 'max-w-md',
  md: 'max-w-lg',
  lg: 'max-w-2xl',
  xl: 'max-w-4xl',
  full: 'max-w-none',
} as const;

export default function PageShell({
  children,
  className = '',
  title,
  subtitle,
  maxWidth = 'md',
  layout = 'center',
}: PageShellProps) {
  const isFill = layout === 'fill';
  const hasNav = Boolean(title);

  return (
    <main
      className={[
        'bg-primary-200 font-custom text-black',
        isFill
          ? 'flex h-dvh w-full flex-col overflow-hidden'
          : 'flex min-h-dvh flex-col items-center p-8',
        !isFill && hasNav ? 'justify-start pt-24' : '',
        className,
      ].join(' ')}
    >
      {hasNav ? (
        <header className="fixed inset-x-0 top-0 z-40 bg-primary-200">
          <div className="mx-auto flex h-20 w-full max-w-5xl items-center justify-center px-4 sm:px-8">
            <div className="min-w-0 text-center">
              <h1 className="truncate text-3xl font-bold">{title}</h1>
              {subtitle ? (
                <p className="truncate text-sm text-black/60">{subtitle}</p>
              ) : null}
            </div>
          </div>
        </header>
      ) : null}

      <div
        className={[
          'relative z-10 w-full',
          !isFill && !hasNav ? 'my-auto' : '',
          MAX_WIDTH[maxWidth],
          isFill ? 'flex min-h-0 flex-1 flex-col' : '',
          isFill && hasNav ? 'pt-16' : '',
        ].join(' ')}
      >
        {children}
      </div>
    </main>
  );
}
