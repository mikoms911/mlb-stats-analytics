import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // cacheComponents(PPR)를 켜면 모든 동적 라우트가 스트리밍되어, 응답 헤더가 먼저 나간 뒤
  // notFound()가 실행되므로 없는 선수·구단에도 HTTP 200이 나간다. 상태 코드를 지키려고 끈다.
  cacheComponents: false,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
