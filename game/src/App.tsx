import { lazy, Suspense, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate, Outlet, useNavigate } from 'react-router-dom';
import { GameProvider } from '@/context/GameContext';
import { getPlaythroughId } from '@/lib/playthrough';
import { playGate, readConsent } from '@/lib/progress';

const WelcomePage = lazy(() => import('@/features/pre-game/components/WelcomePage'));
const WelcomeInfoPage = lazy(() => import('@/features/pre-game/components/WelcomeInfoPage'));
const ConsentPage = lazy(() => import('@/features/pre-game/components/ConsentPage'));
const ProfilePage = lazy(() => import('@/features/pre-game/components/ProfilePage'));
const PlaythroughMenuPage = lazy(
  () => import('@/features/pre-game/components/PlaythroughMenuPage'),
);
const GameIntroPage = lazy(() => import('@/features/pre-game/components/GameIntroPage'));
const AssignmentPage = lazy(
  () => import('@/features/assignment-deadline/components/AssignmentPage'),
);
const SleepDecisionsPage = lazy(
  () => import('@/features/sleep-decisions/components/SleepDecisionsPage'),
);
const SocialInteractionPage = lazy(
  () => import('@/features/social-interaction/components/SocialInteractionPage'),
);
const PilotStudyPage = lazy(() => import('@/features/pss-10/components/PilotStudyPage'));
const QuestionairePage = lazy(() => import('@/features/pss-10/components/QuestionairePage'));
const ResultsPage = lazy(() => import('@/features/post-game/components/ResultsPage'));
const DonePage = lazy(() => import('@/features/post-game/components/DonePage'));

function Gate({ need }: { need: 'consent' | 'play' | 'journey' }) {
  const navigate = useNavigate();
  const dest =
    need === 'consent'
      ? readConsent()
        ? null
        : '/consent'
      : need === 'journey'
        ? playGate() ?? (getPlaythroughId() ? null : '/scenarios')
        : playGate();
  useEffect(() => {
    if (dest) navigate(dest, { replace: true });
  }, [dest, navigate]);
  if (dest) return null;
  return <Outlet />;
}

function Fallback() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-primary-200 font-custom text-xl">
      Loading…
    </div>
  );
}

export default function App() {
  return (
    <GameProvider>
      <BrowserRouter>
        <Suspense fallback={<Fallback />}>
          <Routes>
            <Route path="/" element={<Navigate to="/welcome" replace />} />
            <Route path="/welcome" element={<WelcomePage />} />
            <Route path="/welcome-info" element={<WelcomeInfoPage />} />
            <Route path="/consent" element={<ConsentPage />} />
            <Route element={<Gate need="consent" />}>
              <Route path="/profile" element={<ProfilePage />} />
            </Route>
            <Route element={<Gate need="play" />}>
              <Route path="/scenarios" element={<PlaythroughMenuPage />} />
              <Route path="/game-intro" element={<GameIntroPage />} />
            </Route>
            <Route element={<Gate need="journey" />}>
              <Route path="/play/assignment-deadline" element={<AssignmentPage />} />
              <Route path="/play/sleep-decisions" element={<SleepDecisionsPage />} />
              <Route path="/play/social-interaction" element={<SocialInteractionPage />} />
              <Route path="/pilot-study" element={<PilotStudyPage />} />
              <Route path="/pss10" element={<QuestionairePage />} />
            </Route>
            <Route path="/results" element={<ResultsPage />} />
            <Route path="/done" element={<DonePage />} />
            <Route path="*" element={<Navigate to="/welcome" replace />} />
          </Routes>
        </Suspense>
      </BrowserRouter>
    </GameProvider>
  );
}
