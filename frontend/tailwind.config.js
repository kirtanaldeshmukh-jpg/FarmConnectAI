/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Inter"', '"Noto Sans Kannada"', "system-ui", "sans-serif"],
      },
      colors: {
        agri: {
          50: "#f2fbf4",
          100: "#dff6e4",
          200: "#c0eccb",
          300: "#8edba3",
          400: "#55c274",
          500: "#2fa552",
          600: "#1f853f",
          700: "#1b6a35",
          800: "#19542d",
          900: "#164527",
          950: "#0a2515",
        },
      },
    },
  },
  plugins: [],
};
