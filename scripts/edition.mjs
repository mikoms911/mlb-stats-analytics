// 판을 정해 next를 실행한다: node scripts/edition.mjs <full|public> <build|start|dev> [next 인자...]
// Windows·macOS·Linux에서 같게 동작하도록 환경 변수를 셸 대신 여기서 넣는다 (lib/edition.ts 참고)
import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";

const [edition, command, ...rest] = process.argv.slice(2);
if (!["full", "public"].includes(edition) || !["build", "start", "dev"].includes(command)) {
  console.error("사용법: node scripts/edition.mjs <full|public> <build|start|dev> [next 인자...]");
  process.exit(2);
}

const nextBin = createRequire(import.meta.url).resolve("next/dist/bin/next");
const result = spawnSync(process.execPath, [nextBin, command, ...rest], {
  stdio: "inherit",
  env: { ...process.env, BASEBALL_EDITION: edition },
});
process.exit(result.status ?? 1);
