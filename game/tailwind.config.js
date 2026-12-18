/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        'primary': {
          100: '#bff3ed',
          200: '#a6d6d1',
          300: '#4c7b6f',
        },
        'secondary': {
          100: '#edd7c2',
          200: '#f69222',
        },
      },
      fontFamily: {
        custom: ['"League Spartan"', 'Fredoka', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}