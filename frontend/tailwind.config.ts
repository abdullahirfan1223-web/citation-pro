import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{js,ts,jsx,tsx,mdx}", "./lib/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          900: "#0B1F3A",
          800: "#122C54",
          700: "#1B3B6F",
        },
      },
    },
  },
  plugins: [],
};
export default config;
