import type { NextConfig } from "next";

const nextConfig: NextConfig = {
    reactStrictMode: true,

  // Tắt type check lúc build để dev nhanh hơn
  typescript: {
    ignoreBuildErrors: true,
  },

  // Tắt ESLint trong lúc build
  eslint: {
    ignoreDuringBuilds: true,
  },
};

export default nextConfig;
