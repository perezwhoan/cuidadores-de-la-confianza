import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// En desarrollo (local o GitHub Codespaces) la app llama a /api y Vite la pasa al backend en el puerto 8000.
// Así solo hace falta abrir un puerto (5173) y el backend no queda expuesto.
export default defineConfig({
  plugins: [react()],
  server: {
    allowedHosts: [".app.github.dev"],
    proxy: {
      "/api": {
        // API_DESTINO deja correr varias copias a la vez (cada una con su backend); por defecto, el 8000.
        target: process.env.API_DESTINO ?? "http://localhost:8000",
        changeOrigin: true,
        rewrite: (ruta) => ruta.replace(/^\/api/, ""),
      },
    },
  },
});
