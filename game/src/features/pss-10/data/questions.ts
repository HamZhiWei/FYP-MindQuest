export interface PSS10Question {
  id: number;
  text: string;
  hint: string;
}

export const PSS10_QUESTIONS: PSS10Question[] = [
  {
    id: 1,
    text: 'In the last month, how often have you Been Upset because of something that happened unexpectedly?',
    hint: 'Something happened without warning and it bothered or upset you — for example, bad news, a sudden change of plans, or a surprise problem.',
  },
  {
    id: 2,
    text: 'In the last month, how often have you Felt Unable to Control the important things in your life?',
    hint: 'You felt you could not manage or change the big things that matter — like studies, deadlines, money, or family expectations.',
  },
  {
    id: 3,
    text: 'In the last month, how often have you Felt Nervous and Stressed?',
    hint: 'You felt worried, tense, on edge, or under pressure — even when nothing specific was happening at that moment.',
  },
  {
    id: 4,
    text: 'In the last month, how often have you Felt Difficulties piling up so high you could not overcome them?',
    hint: 'Problems kept stacking up and felt too much to handle — like assignments, sleep, and personal worries all at once.',
  },
  {
    id: 5,
    text: 'In the last month, how often have you Been Angered by things outside your control?',
    hint: 'You felt angry or frustrated because of things you could not change — other people’s actions, delays, rules, or bad luck.',
  },
  {
    id: 6,
    text: 'In the last month, how often have you Felt Confident about your ability to handle your personal problems?',
    hint: 'You felt you could deal with your own problems and figure things out. More often means you usually felt capable.',
  },
  {
    id: 7,
    text: 'In the last month, how often have you Been able to Control Irritations in your life?',
    hint: 'Small annoyances did not get to you — you could stay calm when things were irritating or frustrating.',
  },
  {
    id: 8,
    text: 'In the last month, how often have you Felt that you were On Top of Things?',
    hint: 'You felt organised and in control — you knew what you needed to do and felt you were keeping up with it.',
  },
  {
    id: 9,
    text: 'In the last month, how often have you Felt that things were Going Your Way?',
    hint: 'Life felt like it was working out — plans went smoothly and things turned out the way you hoped.',
  },
  {
    id: 10,
    text: 'In the last month, how often have you Felt you Could Not Cope with all the things you had to do?',
    hint: 'You felt overwhelmed — too many tasks or responsibilities and not enough energy or time to manage them all.',
  },
];

export const PSS10_OPTIONS = [
  { label: 'Never', value: 0 },
  { label: 'Almost never', value: 1 },
  { label: 'Sometimes', value: 2 },
  { label: 'Fairly often', value: 3 },
  { label: 'Very often', value: 4 },
] as const;
