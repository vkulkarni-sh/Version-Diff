/** @type {import('tailwindcss').Config} */
//
// Recoloured to the locked SoundHound / Day-2 LIGHT scheme (white page,
// cream #f3f1eb cards, off-black #0a0a0b text, brand purple #6b43e1,
// pink #e179ff accents). The neutral ramps below are inverted so existing
// dark utility classes (bg-slate-900, text-slate-300, border-slate-700, …)
// render as the light theme without editing every component. Status hues
// stay readable as text and give light tint backgrounds under /alpha.
//
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        // ── SoundHound / Day-2 locked LIGHT scheme ──────────────────────
        // Neutral ramp is INVERTED for a light theme: high shades map to
        // light surfaces (white page / cream cards), low+mid shades map to
        // dark text. This lets every existing bg-/text-/border-slate utility
        // render correctly on a light UI without touching each component.
        slate: {
          50: '#0a0a0b', 100: '#111113', 200: '#1e1e21', 300: '#4e4e4e',
          400: '#696969', 500: '#696969', 600: '#8a867c', 700: '#ddd9cf',
          800: '#ebe8df', 900: '#f3f1eb', 950: '#ffffff',
        },
        gray: {
          50: '#0a0a0b', 100: '#111113', 200: '#1e1e21', 300: '#4e4e4e',
          400: '#696969', 500: '#696969', 600: '#8a867c', 700: '#ddd9cf',
          800: '#ebe8df', 900: '#f3f1eb', 950: '#ffffff',
        },
        zinc: {
          50: '#0a0a0b', 100: '#111113', 200: '#1e1e21', 300: '#4e4e4e',
          400: '#696969', 500: '#696969', 600: '#8a867c', 700: '#ddd9cf',
          800: '#ebe8df', 900: '#f3f1eb', 950: '#ffffff',
        },
        neutral: {
          50: '#0a0a0b', 100: '#111113', 200: '#1e1e21', 300: '#4e4e4e',
          400: '#696969', 500: '#696969', 600: '#8a867c', 700: '#ddd9cf',
          800: '#ebe8df', 900: '#f3f1eb', 950: '#ffffff',
        },
        // Brand purple — links, headings, accents, primary buttons.
        amelia: {
          50: '#f4f0ff', 100: '#e7ddff', 200: '#8b6cf0', 300: '#7c57ea',
          400: '#6b43e1', 500: '#6b43e1', 600: '#5a35c7', 700: '#4b2ba6',
          800: '#3c2285', 900: '#2c1866', 950: '#1d0f45',
        },
        // Stray accent families resolve to brand purple so the UI reads as one system.
        violet: { 50: '#f4f0ff', 100: '#e7ddff', 200: '#8b6cf0', 300: '#7c57ea', 400: '#6b43e1', 500: '#6b43e1', 600: '#5a35c7', 700: '#4b2ba6', 800: '#3c2285', 900: '#2c1866', 950: '#1d0f45' },
        purple: { 50: '#f4f0ff', 100: '#e7ddff', 200: '#8b6cf0', 300: '#7c57ea', 400: '#6b43e1', 500: '#6b43e1', 600: '#5a35c7', 700: '#4b2ba6', 800: '#3c2285', 900: '#2c1866', 950: '#1d0f45' },
        indigo: { 50: '#f4f0ff', 100: '#e7ddff', 200: '#8b6cf0', 300: '#7c57ea', 400: '#6b43e1', 500: '#6b43e1', 600: '#5a35c7', 700: '#4b2ba6', 800: '#3c2285', 900: '#2c1866', 950: '#1d0f45' },
        blue: { 50: '#f4f0ff', 100: '#e7ddff', 200: '#8b6cf0', 300: '#7c57ea', 400: '#6b43e1', 500: '#6b43e1', 600: '#5a35c7', 700: '#4b2ba6', 800: '#3c2285', 900: '#2c1866', 950: '#1d0f45' },
        sky: { 50: '#f4f0ff', 100: '#e7ddff', 200: '#8b6cf0', 300: '#7c57ea', 400: '#6b43e1', 500: '#6b43e1', 600: '#5a35c7', 700: '#4b2ba6', 800: '#3c2285', 900: '#2c1866', 950: '#1d0f45' },
        cyan: { 50: '#f4f0ff', 100: '#e7ddff', 200: '#8b6cf0', 300: '#7c57ea', 400: '#6b43e1', 500: '#6b43e1', 600: '#5a35c7', 700: '#4b2ba6', 800: '#3c2285', 900: '#2c1866', 950: '#1d0f45' },
        // Pink / magenta accent.
        pink: { 50: '#fdf2ff', 100: '#fae0ff', 200: '#f3b8ff', 300: '#ec97ff', 400: '#e179ff', 500: '#e179ff', 600: '#c95fe6', 700: '#a648c0', 800: '#833a98', 900: '#622c72' },
        fuchsia: { 50: '#fdf2ff', 100: '#fae0ff', 200: '#f3b8ff', 300: '#ec97ff', 400: '#e179ff', 500: '#e179ff', 600: '#c95fe6', 700: '#a648c0', 800: '#833a98', 900: '#622c72' },
        // Status — success / warning / danger. Solid stops read as text; the
        // same hues under /10–/30 alpha give the light tint backgrounds.
        emerald: { 50: '#e3f3ef', 100: '#c3e7df', 200: '#8fd0c2', 300: '#4da894', 400: '#008a72', 500: '#00806a', 600: '#006b58', 700: '#005748', 800: '#004539', 900: '#00342b' },
        green: { 50: '#e3f3ef', 100: '#c3e7df', 200: '#8fd0c2', 300: '#4da894', 400: '#008a72', 500: '#00806a', 600: '#006b58', 700: '#005748', 800: '#004539', 900: '#00342b' },
        teal: { 50: '#e3f3ef', 100: '#c3e7df', 200: '#8fd0c2', 300: '#4da894', 400: '#008a72', 500: '#00806a', 600: '#006b58', 700: '#005748', 800: '#004539', 900: '#00342b' },
        amber: { 50: '#faf1e1', 100: '#f3e0bf', 200: '#e3c98f', 300: '#c88a1f', 400: '#a86800', 500: '#9a5f00', 600: '#844f00', 700: '#6d4100', 800: '#593500', 900: '#472a00' },
        yellow: { 50: '#faf1e1', 100: '#f3e0bf', 200: '#e3c98f', 300: '#c88a1f', 400: '#a86800', 500: '#9a5f00', 600: '#844f00', 700: '#6d4100', 800: '#593500', 900: '#472a00' },
        orange: { 50: '#faf1e1', 100: '#f3e0bf', 200: '#e3c98f', 300: '#c88a1f', 400: '#a86800', 500: '#9a5f00', 600: '#844f00', 700: '#6d4100', 800: '#593500', 900: '#472a00' },
        red: { 50: '#fbeae7', 100: '#f5d3cc', 200: '#e7a79b', 300: '#d9654f', 400: '#cf4a34', 500: '#c6432f', 600: '#ab3827', 700: '#8e2e20', 800: '#742519', 900: '#5b1d14' },
        rose: { 50: '#fbeae7', 100: '#f5d3cc', 200: '#e7a79b', 300: '#d9654f', 400: '#cf4a34', 500: '#c6432f', 600: '#ab3827', 700: '#8e2e20', 800: '#742519', 900: '#5b1d14' },
      },
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
