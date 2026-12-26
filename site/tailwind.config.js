/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx}",
    "./components/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: '#087c73',
        charcoal: '#20282b',
        page: '#13191b',
        raised: '#2b363a',
        line: '#3f4d52',
        muted: '#a3b3b8',
        app: {
          900: '#5f4c7c',
          800: '#9178bd',
          700: '#b199da'
        }
      }
    },
  },
  plugins: [],
}
