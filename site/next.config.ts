import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // One build serves every organization's website; never advertise the framework
  poweredByHeader: false,
  // Docker builds set NEXT_OUTPUT=standalone for a small self-contained image (deploy/README.md); `next start` is unchanged
  ...(process.env.NEXT_OUTPUT === "standalone" ? { output: "standalone" as const } : {}),
};

export default nextConfig;
