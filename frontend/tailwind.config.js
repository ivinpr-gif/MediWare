/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        primary: "#B01913",
        "primary-dark": "#8E120E",
        "primary-container": "#FFEDEA",
        "on-primary-container": "#690002",
        secondary: "#E6B06C",
        "secondary-container": "#FFEEDE",
        "on-secondary-container": "#462A00",
        surface: "#EBEBDA",
        "surface-alt": "#F5F5E8",
        "surface-card": "#FFFFFF",
        "surface-muted": "#E3E4D3",
        "outline-warm": "#C7C8B7",
        espresso: "#2A1512",
        "espresso-muted": "#6B5B55",
        "dark-panel": "#2A1512",
        "dark-panel-hover": "#422A27",
        "status-available": "#2E7D4F",
        "status-available-bg": "#E8F5ED",
        "status-available-text": "#164A2C",
        "status-verification": "#E6B06C",
        "status-verification-bg": "#FFEEDE",
        "status-verification-text": "#462A00",
        "status-unavailable": "#5C0F0B",
        "status-unavailable-bg": "#FBECEB",
        // Keep brand alias mapped to warm crimson/gold palette for compatibility
        brand: {
          50: "#FFEDEA",
          100: "#FFEEDE",
          200: "#E6B06C",
          500: "#B01913",
          600: "#B01913",
          700: "#8E120E",
          900: "#2A1512",
        },
      },
      fontFamily: {
        display: ['"Plus Jakarta Sans"', "sans-serif"],
        headline: ['"Plus Jakarta Sans"', "sans-serif"],
        body: ['"Inter"', "sans-serif"],
      },
      boxShadow: {
        warm: "0 8px 30px -6px rgba(42, 21, 18, 0.08)",
      },
    },
  },
  plugins: [],
};
