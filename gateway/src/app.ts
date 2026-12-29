import Fastify, { type FastifyError } from "fastify";

export function createApp(logger = true) {
  // logger = true: 값을 안 넘기면 true 사용. 테스트에서는 createApp(false)로 로그를 끔
  const app = Fastify({
    logger,
    ajv: { customOptions: { coerceTypes: false } },
  });
  // ajv: Fastify가 사용하는 입력 검사기
  // coerceTypes: false → 숫자 123을 글자 "123"으로 자동 변환하지 않음
  app.setErrorHandler<FastifyError>((error, request, reply) => {
    const statusCode = error.statusCode ?? 500;
    // 처리 중 잡히지 않은 오류가 도착하는 곳 (Java의 @ControllerAdvice)

    if (statusCode < 500) {
      return reply.status(statusCode).send({ error: error.message });
    }

    //서버 에러 500번대
    request.log.error(error, "unhandled error");
    return reply.status(500).send({ error: "internal server error" });
  });

  return app;
}

export function stringBody(...fields: string[]) {
  return {
    body: {
      type: "object",
      properties: Object.fromEntries(
        //Object.fromEntries: 이름과 값의 쌍을 객체로 합침. Java의 Collectors.toMap().
        fields.map((field) => [field, { type: "string" }]),
      ),
    },
  };
}

//{
//  body: {
//    type: "object",
//    properties: {
//      email: { type: "string" },
//      password: { type: "string" }
//    }
//  }
//}
