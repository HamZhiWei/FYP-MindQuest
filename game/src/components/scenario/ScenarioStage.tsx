import ChoiceButton from './ChoiceButton';

export interface ScenarioChoice {
  key: string;
  label: string;
}

interface ScenarioStageProps {
  situation: string;
  choices: ScenarioChoice[];
  onChoose: (choiceKey: string) => void;
  disabled?: boolean;
  image?: string;
  imageClassName?: string;
}

export default function ScenarioStage({
  situation,
  choices,
  onChoose,
  disabled = false,
  image,
  imageClassName,
}: ScenarioStageProps) {
  return (
    <div className="flex w-full flex-col gap-6">
      {image && (
        <img
          src={image}
          alt=""
          className={`mx-auto max-h-40 w-auto object-contain ${imageClassName ?? ''}`}
        />
      )}
      <p className="rounded-3xl bg-secondary-100 p-4 text-2xl text-center font-semibold leading-relaxed whitespace-pre-line">
        {situation}
      </p>

      <div className="flex flex-col gap-3">
        {choices.map((choice) => (
          <ChoiceButton
            key={choice.key}
            label={choice.label}
            disabled={disabled}
            onClick={() => onChoose(choice.key)}
          />
        ))}
      </div>
    </div>
  );
}
