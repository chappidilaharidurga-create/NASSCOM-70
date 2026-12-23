/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        void: '#050505',
        surface: '#111111',
        elevated: '#171717',
        charcoal: '#252525',
        neon: '#B6FF4A',
        cyan: '#35D9FF',
        ink: '#F5F7F2',
        muted: '#9A9F9A',
        verdict: {
          verified: '#B6FF4A',
          misleading: '#FF5D6C',
          unverified: '#F5B841',
          mixed: '#35D9FF',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
      },
      borderRadius: {
        card: '1rem',
      },
      boxShadow: {
        subtle: '0 8px 30px rgba(0, 0, 0, 0.45)',
        neon: '0 0 0 1px rgba(182, 255, 74, 0.25), 0 8px 24px rgba(182, 255, 74, 0.08)',
        cyan: '0 0 0 1px rgba(53, 217, 255, 0.25), 0 8px 24px rgba(53, 217, 255, 0.08)',
      },
      backgroundImage: {
        'grid-subtle':
          'linear-gradient(to right, rgba(255,255,255,0.03) 1px, transparent 1px), linear-gradient(to bottom, rgba(255,255,255,0.03) 1px, transparent 1px)',
      },
    },
  },
  plugins: [],
};
