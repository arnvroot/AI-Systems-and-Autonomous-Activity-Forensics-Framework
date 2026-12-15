import type { NextConfig } from 'next';
const config: NextConfig = {
  output: 'standalone',
  // Next's dev server binds 0.0.0.0 while Playwright/browser use loopback.
  // These are hostnames (without scheme or port), as required by Next.js.
  allowedDevOrigins: ['127.0.0.1', 'localhost'],
};
export default config;
