
import { apiRequest } from "./api";
import type { Product } from "../types/inventory";
import { stockStatus } from "../lib/inventory";

export type ApiProduct = {
  id: number;
  sku: string;
  ean: string | null;
  nome: string;
  categoria: string;
  descricao: string | null;
  preco_custo_centavos?: number;
  preco_venda_centavos: number;
  ativo: boolean;
  quantidade_atual: number;
  estoque_minimo: number;
  criado_em: string;
  atualizado_em: string;
  estoque_atualizado_em: string;
};

export type ProductPayload = {
  sku: string;
  ean: string | null;
  nome: string;
  categoria: string;
  descricao: string | null;
  estoque_minimo: number;
  preco_custo_centavos?: number;
  preco_venda_centavos?: number;
};

export function mapApiProduct(item: ApiProduct): Product {
  return {
    id: item.id,
    name: item.nome,
    sku: item.sku,
    category: item.categoria,
    stock: item.quantidade_atual,
    minimum: item.estoque_minimo,
    price: item.preco_venda_centavos / 100,
    costPrice:
      item.preco_custo_centavos === undefined
        ? undefined
        : item.preco_custo_centavos / 100,
    ean: item.ean,
    description: item.descricao,
    active: item.ativo,
    status: item.ativo
      ? stockStatus(item.quantidade_atual, item.estoque_minimo)
      : "Inativo",
  };
}

export async function listProducts(): Promise<Product[]> {
  const response = await apiRequest<ApiProduct[]>("/produtos");
  return response.map(mapApiProduct);
}

export async function createProduct(
  payload: ProductPayload,
): Promise<Product> {
  const response = await apiRequest<ApiProduct>("/produtos", {
    method: "POST",
    body: JSON.stringify(payload),
  });

  return mapApiProduct(response);
}

export async function updateProduct(
  id: number,
  payload: Partial<ProductPayload>,
): Promise<Product> {
  const response = await apiRequest<ApiProduct>(
    `/produtos/${id}`,
    {
      method: "PATCH",
      body: JSON.stringify(payload),
    },
  );

  return mapApiProduct(response);
}
