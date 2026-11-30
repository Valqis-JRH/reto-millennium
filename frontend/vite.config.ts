import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// En desarrollo, /api se redirige al servidor FastAPI (puerto 8000).
// Nombres fijos para el código y los estilos; las fuentes conservan su nombre.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
  build: {
    rollupOptions: {
      output: { entryFileNames: "assets/app.js", chunkFileNames: "assets/[name].js", assetFileNames: (info) => (info.name?.endsWith(".css") ? "assets/app.css" : "assets/[name][extname]") },
    },
  },
});
