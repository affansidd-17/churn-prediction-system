const backend = process.env.BACKEND_URL || "http://localhost:8000";

export default {
  output: "standalone",
  skipTrailingSlashRedirect: true,
  rewrites: async () => [{ source: "/api/:path*/", destination: `${backend}/api/:path*/` }],
};
