import { ArrowLeft, ArrowRight } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import PageShell from '@/components/layout/PageShell';
import Button from '@/components/ui/Button';

export default function WelcomeInfoPage() {
  const navigate = useNavigate();

  return (
    <PageShell maxWidth="lg">
      <div className="flex flex-col gap-10">
        <div className="grid items-center gap-8 sm:grid-cols-2">
          <div>
            <h1 className="mb-4 text-4xl font-bold">Hi there!</h1>
            <p className="text-xl leading-relaxed">
              You will go through a few short game scenarios based on student life.
              There are no right or wrong answers — just respond naturally.
              This will only take about 5–10 minutes.
            </p>
          </div>
          <img
            src="/images/background/welcome-info-survey-form.png"
            alt="Survey checklist"
            className="mx-auto max-h-56 w-auto object-contain"
          />
        </div>
        <div className="flex items-center justify-between">
          <Button label="Back" icon={<ArrowLeft className="size-5" aria-hidden />} onClick={() => navigate('/welcome')} />
          <Button label="Next" endIcon={<ArrowRight className="size-5" aria-hidden />} onClick={() => navigate('/consent')} />
        </div>
      </div>
    </PageShell>
  );
}
