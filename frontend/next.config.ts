import type { NextConfig } from "next";

const API = process.env.API_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  // Local Qwen can take over a minute on the first answer; the default 30s proxy timeout drops it.
  experimental: { proxyTimeout: 600_000 },
  // Same-origin API: the browser talks to /api/*, Next forwards to FastAPI, so the session cookie needs no CORS.
  async rewrites() { return [{ source: "/api/:path*", destination: `${API}/api/:path*` }]; },
};

export default nextConfig;
