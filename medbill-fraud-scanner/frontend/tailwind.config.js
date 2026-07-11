/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./app/**/*.{js,ts,jsx,tsx,mdx}", "./components/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        flag: {
          high: "#B91C1C",
          medium: "#B45309",
          low: "#6B7280",
        },
      },
    },
  },
  plugins: [],
};
