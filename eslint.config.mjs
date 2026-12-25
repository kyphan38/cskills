import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  // skills/synced/ holds skills copied in from claude.ai as they are; they are not this site's code.
  globalIgnores([".claude/**", ".next/**", "out/**", "build/**", "next-env.d.ts", "skills/synced/**"]),
]);

export default eslintConfig;
