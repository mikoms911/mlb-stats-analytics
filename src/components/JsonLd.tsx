// 구조화 데이터(JSON-LD) 한 덩어리. 값에 '<'가 들어가도 </script>로 끊기지 않게 유니코드로 바꾼다
// (Next 16 문서 guides/json-ld.md의 권고). 실행 코드가 아니라 데이터라 next/script가 아니라 맨 <script>를 쓴다.
export function JsonLd({ data }: { data: object | object[] }) {
  return (
    <script
      type="application/ld+json"
      dangerouslySetInnerHTML={{ __html: JSON.stringify(data).replace(/</g, "\\u003c") }}
    />
  );
}
