/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#111B2B",
        midnight: "#18283B",
        porcelain: "#F7F6F2",
        ivory: "#EFEEE7",
        teal: { DEFAULT: "#20A89A", dark: "#17857A" },
        sage: "#8BAE9E",
        slateSoft: "#82909E",
        amberSignal: "#E6AD58",
        coralMuted: "#D97870",
      },
      fontFamily: {
        display: ['"Plus Jakarta Sans"', "Manrope", "sans-serif"],
        sans: ["Inter", "system-ui", "sans-serif"],
        editorial: ['"DM Sans"', "Georgia", "serif"],
      },
    },
  },
  plugins: [],
};
