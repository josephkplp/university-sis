import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The API is reached through VITE_API_URL (see .env.example). During local
// development the same value points at the Django server on port 8000.
// VITE_BASE is "/university-sis/" when served from GitHub Pages and "/" elsewhere.
export default defineConfig({
  base: process.env.VITE_BASE ?? "/",
  plugins: [react()],
  build: {
    // Split big vendor libraries so the first screen loads faster on mobile data.
    rollupOptions: {
      output: {
        manualChunks: {
          react: ["react", "react-dom", "react-router-dom", "react-redux", "@reduxjs/toolkit"],
          mui: ["@mui/material", "@mui/icons-material", "@emotion/react", "@emotion/styled"],
        },
      },
    },
  },
  test: { environment: "node" },
});
