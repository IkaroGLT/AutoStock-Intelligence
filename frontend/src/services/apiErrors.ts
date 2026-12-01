
export class ApiError extends Error {
  readonly status: number;
  readonly detail: unknown;

  constructor(status: number, detail: unknown) {
    super(ApiError.getMessage(detail, status));

    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }

  private static getMessage(detail: unknown, status: number): string {
    if (typeof detail === "string") {
      return detail;
    }

    if (Array.isArray(detail)) {
      return detail
        .map((item) => {
          if (
            typeof item === "object" &&
            item !== null &&
            "msg" in item
          ) {
            return String(item.msg);
          }

          return String(item);
        })
        .join("; ");
    }

    if (
      typeof detail === "object" &&
      detail !== null &&
      "message" in detail
    ) {
      return String(detail.message);
    }

    const messages: Record<number, string> = {
      400: "Requisição inválida.",
      401: "Sessão expirada ou não autenticada.",
      403: "Você não possui permissão para esta operação.",
      404: "Recurso não encontrado.",
      409: "Conflito ao processar a operação.",
      422: "Os dados enviados são inválidos.",
      500: "Erro interno do servidor.",
      503: "Serviço temporariamente indisponível.",
    };

    return messages[status] ?? `Erro na comunicação com a API (${status}).`;
  }
}
