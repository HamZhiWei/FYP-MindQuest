import { useEffect, useId, useRef, useState } from 'react';
import type { KeyboardEvent } from 'react';
import { ChevronDown } from 'lucide-react';
import type { ProfileData } from '@/types';

const clickSound = new Audio('/assets/audio/click.wav');

interface SelectFieldProps {
  label: string;
  field: keyof ProfileData;
  value: string;
  options: string[];
  onChange: (field: keyof ProfileData, value: string) => void;
}

function playClick() {
  clickSound.currentTime = 0;
  clickSound.play().catch(() => {});
}

export default function SelectField({ label, field, value, options, onChange }: SelectFieldProps) {
  const [open, setOpen] = useState(false);
  const [dropUp, setDropUp] = useState(false);
  const [active, setActive] = useState(0);
  const [query, setQuery] = useState('');
  const rootRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const listRef = useRef<HTMLUListElement>(null);
  const listId = useId();

  const needle = query.trim().toLowerCase();
  const filtered = needle
    ? options.filter((opt) => opt.toLowerCase().includes(needle))
    : options;
  const items = needle ? filtered : ['', ...filtered];
  const current = items.length === 0 ? 0 : Math.min(active, items.length - 1);

  useEffect(() => {
    if (!open) return;
    inputRef.current?.focus();
    function onPointer(event: MouseEvent) {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    }
    document.addEventListener('mousedown', onPointer);
    return () => document.removeEventListener('mousedown', onPointer);
  }, [open]);

  useEffect(() => {
    if (!open) return;
    listRef.current?.querySelector('[data-active="true"]')?.scrollIntoView({ block: 'nearest' });
  }, [open, current, query]);

  function choose(next: string) {
    playClick();
    onChange(field, next);
    setQuery('');
    setOpen(false);
  }

  function placeMenu() {
    const input = inputRef.current;
    const root = rootRef.current;
    if (!input || !root) return;
    const rect = input.getBoundingClientRect();
    const spaceBelow = window.innerHeight - rect.bottom;
    const spaceAbove = rect.top;
    const menu = 240;
    const next = root.parentElement?.nextElementSibling;
    const gap = next ? next.getBoundingClientRect().top - rect.bottom : spaceBelow;
    setDropUp(gap < menu ? spaceAbove > 120 : spaceBelow < menu);
  }

  function openMenu() {
    if (open) return;
    playClick();
    setQuery('');
    setActive(0);
    placeMenu();
    setOpen(true);
  }

  function onInputKey(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'ArrowDown') {
      event.preventDefault();
      if (!open) openMenu();
      else setActive((index) => Math.min(items.length - 1, index + 1));
    } else if (event.key === 'ArrowUp') {
      event.preventDefault();
      if (open) setActive((index) => Math.max(0, index - 1));
    } else if (event.key === 'Enter' && open && items.length > 0) {
      event.preventDefault();
      choose(items[current]);
    } else if (event.key === 'Escape') {
      setQuery('');
      setOpen(false);
    }
  }

  return (
    <div ref={rootRef} className="flex w-full flex-col gap-1">
      <label htmlFor={listId} className="font-custom text-lg text-black">
        {label}
      </label>
      <div className="relative">
        <div
          className={[
            'flex w-full items-center rounded border-2 bg-white font-custom text-black',
            open ? 'border-[#e19c50]' : 'border-[#d08a45]',
          ].join(' ')}
        >
          <input
            ref={inputRef}
            id={listId}
            role="combobox"
            aria-expanded={open}
            aria-controls={`${listId}-list`}
            aria-autocomplete="list"
            value={open ? query : value}
            placeholder={open ? 'Type to search' : '— select —'}
            onChange={(event) => {
              setQuery(event.target.value);
              setActive(0);
              if (!open) {
                placeMenu();
                setOpen(true);
              }
            }}
            onFocus={() => {
              if (!open) openMenu();
            }}
            onKeyDown={onInputKey}
            className="w-full bg-transparent p-2 text-left outline-none placeholder:text-black/45"
          />
          <button
            type="button"
            aria-label={open ? `Close ${label}` : `Open ${label}`}
            onClick={() => {
              if (open) {
                playClick();
                setQuery('');
                setOpen(false);
              } else {
                openMenu();
              }
            }}
            className="px-2"
          >
            <ChevronDown className={['size-5 shrink-0 transition-transform', open ? 'rotate-180' : ''].join(' ')} aria-hidden />
          </button>
        </div>
        {open ? (
          <ul
            ref={listRef}
            id={`${listId}-list`}
            role="listbox"
            aria-label={label}
            className={[
              'absolute z-30 max-h-60 w-full overflow-auto rounded border-2 border-[#e19c50] bg-white py-1 font-custom text-black shadow-sm',
              dropUp ? 'bottom-full mb-1' : 'top-full mt-1',
            ].join(' ')}
          >
            {items.length === 0 ? (
              <li className="px-3 py-2 text-black/45">No matches</li>
            ) : (
              items.map((opt, index) => (
                <li key={opt || 'empty'} role="presentation">
                  <button
                    type="button"
                    role="option"
                    aria-selected={value === opt}
                    data-active={index === current}
                    onMouseEnter={() => setActive(index)}
                    onClick={() => choose(opt)}
                    className={[
                      'w-full whitespace-normal px-3 py-2 text-left',
                      index === current ? 'bg-[#f6d7b0]' : 'hover:bg-[#f8e7cf]',
                    ].join(' ')}
                  >
                    {opt || '— select —'}
                  </button>
                </li>
              ))
            )}
          </ul>
        ) : null}
      </div>
    </div>
  );
}
