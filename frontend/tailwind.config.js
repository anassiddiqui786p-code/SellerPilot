/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          dark: "#1E1B4B", // Deep Indigo
          primary: "#2563EB", // Electric Blue
          hover: "#1D4ED8",
          light: "#EFF6FF",
          accent: "#38BDF8",
        },
        surface: {
          DEFAULT: "#FFFFFF",
          subtle: "#F8FAFC",
          muted: "#F1F5F9",
          border: "#E2E8F0"
        }
      }
    },
  },
  plugins: [],
}
