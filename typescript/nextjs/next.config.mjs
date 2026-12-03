/** @type {import('next').NextConfig} */
const nextConfig = {
  // The demo is built in CI; do not run ESLint during `next build`.
  eslint: { ignoreDuringBuilds: true },
};
export default nextConfig;
