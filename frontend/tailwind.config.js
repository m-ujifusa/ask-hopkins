/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/**/*.{js,jsx,ts,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Poppins', 'system-ui', 'sans-serif'],
      },
      colors: {
        // Hopkins orange from hopkinsmn.com
        hopkins: {
          50: '#fffbeb',
          100: '#fef3c7',
          200: '#fde68a',
          300: '#fcd34d',
          400: '#F6A137',  // Primary Hopkins orange
          500: '#f59e0b',
          600: '#d97706',
          700: '#b45309',
          800: '#92400e',
          900: '#78350f',
        },
        // Keep raspberry for the logo/branding elements
        raspberry: {
          50: '#fdf2f4',
          100: '#fce7eb',
          200: '#f9cbd5',
          300: '#f4a3b3',
          400: '#ed7490',
          500: '#C8102E',  // Matches raspberry logo
          600: '#a50d26',
          700: '#8a0b20',
          800: '#70091a',
          900: '#5c0816',
          950: '#450726',
        },
        neutral: {
          50: '#fafaf9',
          100: '#f5f5f4',
          200: '#e7e5e4',
          300: '#d6d3d1',
          400: '#a8a29e',
          500: '#78716c',
          600: '#57534e',
          700: '#44403c',
          800: '#292524',
          900: '#1c1917',
        }
      }
    },
  },
  plugins: [],
}
