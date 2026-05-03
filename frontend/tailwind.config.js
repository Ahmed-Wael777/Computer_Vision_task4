/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'sans-serif'],
      },
      colors: {
        surface: {
          900: '#0d0f14',
          800: '#13161e',
          700: '#1a1e2a',
          600: '#222738',
          500: '#2c3248',
        },
        accent: {
          400: '#818cf8',
          500: '#6366f1',
          600: '#4f46e5',
        },
        success: '#22c55e',
        danger:  '#ef4444',
        warn:    '#f59e0b',
      },
    },
  },
  plugins: [],
}
