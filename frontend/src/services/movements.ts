
import { apiRequest } from "./api";
import type { Movement } from "../types/inventory";

type ApiMovement = {
  id: number;
  produto_id: number;
  produto_nome: string;
  tipo: "ENTRADA" | "SAIDA" | "AJUSTE";
  quantidade_anterior: number;
  quantidade_nova: number;
  quantidade_movimentada: number;
  motivo: string;
  origem: string;
  referencia_externa: string | null;
  criado_em: string;
  corrigida: number | boolean;
  correction_of: number | null;
};

export type MovementPayload = {
  produto_id: number;
  tipo: "ENTRADA" | "SAIDA";
  quantidade: number;
  motivo: string;
};

export type CorrectionPreview = {
  movimentacao_original_id: number;
  produto_id: number;
  quantidade_original: number;
  quantidade_correta: number;
  diferenca: number;
  saldo_atual: number;
  saldo_projetado: number;
  permitida: boolean;
};

export type CorrectionPayload = {
  quantidade_correta: number;
  justificativa: string;
  saldo_esperado: number;
};

export type CorrectionResponse = {
  correcao_id: number;
  movimentacao_original_id: number;
  movimentacao_compensatoria_id: number;
  produto_id: number;
  quantidade_original: number;
  quantidade_correta: number;
  diferenca: number;
  saldo_anterior: number;
  saldo_novo: number;
  justificativa: string;
  usuario_id: number;
  criado_em: string;
};

function mapMovementType(
  type: ApiMovement["tipo"],
): Movement["type"] {
  switch (type) {
    case "ENTRADA":
      return "Entrada";
    case "SAIDA":
      return "Saída";
    case "AJUSTE":
      return "Correção";
  }
}

function formatMovementDate(value: string): string {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return date.toLocaleString("pt-BR");
}

export function mapApiMovement(item: ApiMovement): Movement {
  return {
    id: item.id,
    productId: item.produto_id,
    product: item.produto_nome,
    type: mapMovementType(item.tipo),
    quantity: item.quantidade_nova - item.quantidade_anterior,
    date: formatMovementDate(item.criado_em),
    before: item.quantidade_anterior,
    after: item.quantidade_nova,
    note: item.motivo,
    correctionOf: item.correction_of ?? undefined,
    corrected:
      item.corrigida === true || item.corrigida === 1,
  };
}

export async function listMovements(): Promise<Movement[]> {
  const response = await apiRequest<ApiMovement[]>("/movimentacoes");

  return response.map(mapApiMovement);
}

export async function createMovement(
  payload: MovementPayload,
): Promise<void> {
  await apiRequest("/movimentacoes", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function previewCorrection(
  movementId: number,
  correctQuantity: number,
): Promise<CorrectionPreview> {
  const query = new URLSearchParams({
    quantidade_correta: String(correctQuantity),
  });

  return apiRequest<CorrectionPreview>(
    `/movimentacoes/${movementId}/correcao/previa?${query.toString()}`,
  );
}

export async function createCorrection(
  movementId: number,
  payload: CorrectionPayload,
): Promise<CorrectionResponse> {
  return apiRequest<CorrectionResponse>(
    `/movimentacoes/${movementId}/correcao`,
    {
      method: "POST",
      headers: {
        "Idempotency-Key": crypto.randomUUID(),
      },
      body: JSON.stringify(payload),
    },
  );
}
