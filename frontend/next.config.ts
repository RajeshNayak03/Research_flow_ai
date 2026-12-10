import type { NextConfig } from "next";

const API = process.env.API_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  // Same-origin API: the browser talks to /api/*, Next forwards to FastAPI, so the session cookie needs no CORS.
  async rewrites() { return [{ source: "/api/:path*", destination: `${API}/api/:path*` }]; },
};

export default nextConfig;
