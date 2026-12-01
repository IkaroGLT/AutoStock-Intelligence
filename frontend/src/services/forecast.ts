import { apiRequest } from "./api";

import type {
  ListaPrevisoesResponse,
  ResultadoPrevisao,
} from "../types/forecast";

export async function listarPrevisoes(
  dias: number = 7,
): Promise<ListaPrevisoesResponse> {
  return apiRequest<ListaPrevisoesResponse>(
    `/previsoes?dias=${encodeURIComponent(dias)}`,
  );
}

export async function obterPrevisao(
  produtoId: number,
  dias: number = 7,
): Promise<ResultadoPrevisao> {
  return apiRequest<ResultadoPrevisao>(
    `/previsoes/${encodeURIComponent(produtoId)}?dias=${encodeURIComponent(dias)}`,
  );
}