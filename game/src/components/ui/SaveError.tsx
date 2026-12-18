import Button from './Button';

interface SaveErrorProps {
  message: string;
  onRetry: () => void;
}

export default function SaveError({ message, onRetry }: SaveErrorProps) {
  if (!message) return null;

  return (
    <div role="alert" className="mb-4 rounded-2xl bg-white/80 p-4 text-center">
      <p className="mb-3 text-base font-semibold">{message}</p>
      <Button label="Try again" onClick={onRetry} />
    </div>
  );
}
