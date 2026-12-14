import type { NextConfig } from "next";

const config: NextConfig = {
  experimental: { serverActions: { bodySizeLimit: "2mb" } },
  output: process.env.BUILD_STANDALONE === "1" ? "standalone" : undefined,
};

export default config;
