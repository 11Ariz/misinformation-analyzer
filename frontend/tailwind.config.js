/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: { DEFAULT: '#0B1120', sidebar: '#111827', card: '#151F32', secondary: '#1E293B' },
        accent: { DEFAULT: '#38BDF8', secondary: '#6366F1' },
        success: '#22C55E',
        warning: '#F59E0B',
        danger: '#EF4444',
        text: { primary: '#F8FAFC', secondary: '#94A3B8' },
      },
      fontFamily: { sans: ['Inter', 'system-ui', 'sans-serif'] },
    },
  },
  plugins: [],
}
