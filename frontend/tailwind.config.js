/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        myntra: {
          pink: "#FF3F6C",
          dark: "#282C3F",
          gray: "#94969F",
        },
      },
    },
  },
  plugins: [],
};
