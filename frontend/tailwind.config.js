/** @type {import('tailwindcss').Config} */
export default {
  content: ['./src/**/*.{html,js,svelte,ts}'],
  theme: {
    extend: {
      colors: {
        background: '#000000', // Absolute Black
        surface: '#09090b',    // Slightly offset for cards
        border: '#27272a',     // Subtle borders
        primary: '#ffffff',    // High contrast text
        muted: '#a1a1aa',
        accent: '#3b82f6',     // Action color (Blue)
        danger: '#ef4444',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
