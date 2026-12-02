import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    // Unit tests cover extracted pure helpers only. Browser-flow coverage
    // stays in the existing Playwright suite under e2e/.
    include: ["src/**/*.test.ts"],
    exclude: ["e2e/**", "node_modules/**", "dist/**"],
    environment: "node",
  },
});
