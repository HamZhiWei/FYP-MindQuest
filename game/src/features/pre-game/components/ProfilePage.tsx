import { ArrowLeft, ArrowRight } from 'lucide-react';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import PageShell from '@/components/layout/PageShell';
import Button from '@/components/ui/Button';
import SelectField from '@/components/ui/SelectField';
import { useGame } from '@/context/GameContext';
import { profileIsComplete } from '@/lib/progress';
import type { ProfileData } from '@/types';
import {
  GENDER_OPTIONS,
  EDUCATION_CHOICES,
  FACULTY_OPTIONS,
  PASUM_PROGRAMME_OPTIONS,
  YEAR_OPTIONS,
} from '@/features/pre-game/data/constant';

function tipFor(data: ProfileData): string {
  if (!(data.gender ?? '').trim() || !(data.educationCategory ?? '').trim()) {
    return 'Please select your gender and higher education category before continuing.';
  }
  if (data.educationCategory === 'PASUM') return 'Please select your programme before continuing.';
  if (!(data.faculty ?? '').trim()) return 'Please select your faculty before continuing.';
  if (!(data.yearOfStudy ?? '').trim()) return 'Please select your year of study before continuing.';
  return 'Please select your gender and higher education category before continuing.';
}

export default function ProfilePage() {
  const navigate = useNavigate();
  const { profileData, setProfileData } = useGame();
  const [showTip, setShowTip] = useState(false);

  const handleChange = (field: keyof ProfileData, value: string) => {
    const stored = field === 'educationCategory'
      ? EDUCATION_CHOICES.find((choice) => choice.label === value)?.value ?? value
      : value;
    const next: ProfileData = { ...profileData, [field]: stored };
    if (field === 'educationCategory') {
      if (stored !== 'Undergraduate') next.yearOfStudy = '';
      const allowed = stored === 'PASUM'
        ? PASUM_PROGRAMME_OPTIONS
        : stored === 'Undergraduate'
          ? FACULTY_OPTIONS
          : [];
      if (!allowed.includes(next.faculty ?? '')) next.faculty = '';
    }
    setProfileData(next);
    if (value.trim()) setShowTip(false);
  };

  function handleNext() {
    if (!profileIsComplete(profileData)) {
      setShowTip(true);
      return;
    }
    setShowTip(false);
    navigate('/scenarios');
  }

  return (
    <PageShell>
      <h1 className="mb-2 text-4xl font-bold">About You</h1>
      <p className="mb-6 text-xl">
        Please provide some basic information for analysis (all anonymous)
      </p>
      <div className="mb-8 flex flex-col gap-5">
        <SelectField
          label="Gender"
          field="gender"
          value={profileData.gender ?? ''}
          options={GENDER_OPTIONS}
          onChange={handleChange}
        />
        <SelectField
          label="Higher education category"
          field="educationCategory"
          value={EDUCATION_CHOICES.find((choice) => choice.value === profileData.educationCategory)?.label ?? ''}
          options={EDUCATION_CHOICES.map((choice) => choice.label)}
          onChange={handleChange}
        />
        {profileData.educationCategory === 'PASUM' && (
          <SelectField
            label="Programme"
            field="faculty"
            value={profileData.faculty ?? ''}
            options={PASUM_PROGRAMME_OPTIONS}
            onChange={handleChange}
          />
        )}
        {profileData.educationCategory === 'Undergraduate' && (
          <>
            <SelectField
              label="Year of Study"
              field="yearOfStudy"
              value={profileData.yearOfStudy ?? ''}
              options={YEAR_OPTIONS}
              onChange={handleChange}
            />
            <SelectField
              label="Faculty"
              field="faculty"
              value={profileData.faculty ?? ''}
              options={FACULTY_OPTIONS}
              onChange={handleChange}
            />
          </>
        )}
      </div>

      {showTip && (
        <p role="alert" className="mb-4 text-center text-base font-semibold">
          {tipFor(profileData)}
        </p>
      )}

      <div className="flex items-center justify-between">
        <Button label="Back" icon={<ArrowLeft className="size-5" aria-hidden />} onClick={() => navigate('/consent')} />
        <Button label="Next" endIcon={<ArrowRight className="size-5" aria-hidden />} onClick={handleNext} />
      </div>
    </PageShell>
  );
}
