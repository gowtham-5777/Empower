import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
export default defineConfig(({ mode }) => ({
  plugins: [
    react(),
    {
      name: "social-preview-origin",
      transformIndexHtml(html) {
        const host = process.env.VERCEL_PROJECT_PRODUCTION_URL;
        const origin = process.env.VITE_SITE_URL || (host && "https://" + host);
        if (!origin) return html;
        const site = new URL(origin).origin;
        return html
          .replaceAll(
            'content="/og-card.png"',
            'content="' + site + '/og-card.png"',
          )
          .replace(
            "</head>",
            '<meta property="og:url" content="' + site + '/" /></head>',
          );
      },
    },
  ],
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
  preview: {
    proxy: {
      "/api":
        mode === "e2e" ? "http://127.0.0.1:8175" : "http://127.0.0.1:8000",
    },
  },
}));
