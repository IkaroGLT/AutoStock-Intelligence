
import type { Movement, Product } from "../types/inventory";

export const normalizeSku = (value: string): string =>
  value.trim().toUpperCase();

export function stockStatus(
  stock: number,
  minimum: number,
): Product["status"] {
  if (stock === 0) return "Sem estoque";

  return stock <= minimum
    ? "Abaixo do mínimo"
    : "Em estoque";
}

type ProductValidationInput = {
  name: string;
  sku: string;
  category: string;
  minimum: string;
  price: string;
  costPrice: string;
};

export function validateProduct(
  input: ProductValidationInput,
  products: Product[],
  editingId: number | null,
  isAdmin: boolean,
): string | null {
  if (
    !input.name.trim() ||
    !normalizeSku(input.sku) ||
    !input.category.trim()
  ) {
    return "Preencha nome, SKU e categoria do produto.";
  }

  const normalizedSku = normalizeSku(input.sku);

  if (
    products.some(
      (product) =>
        product.id !== editingId &&
        normalizeSku(product.sku) === normalizedSku,
    )
  ) {
    return "Esse SKU já está cadastrado. Informe um SKU único.";
  }

  const minimum = Number(input.minimum);

  if (
    input.minimum.trim() === "" ||
    !Number.isInteger(minimum) ||
    minimum < 0
  ) {
    return "O estoque mínimo deve ser um número inteiro não negativo.";
  }

  if (isAdmin) {
    const price = input.price.trim() === ""
      ? 0
      : Number(input.price);

    const costPrice = input.costPrice.trim() === ""
      ? 0
      : Number(input.costPrice);

    if (
      !Number.isFinite(price) ||
      price < 0 ||
      !Number.isFinite(costPrice) ||
      costPrice < 0
    ) {
      return "Informe valores comerciais válidos e não negativos.";
    }
  }

  return null;
}

// Movimentos legados só podem ser associados pelo nome quando ele for único.
// Não inferir um ID arbitrário evita corrigir o estoque de outro produto.
export function resolveMovementProduct(
  products: Product[],
  movement: Movement,
): Product | undefined {
  if (movement.productId !== undefined) {
    return products.find(
      (product) => product.id === movement.productId,
    );
  }

  const matches = products.filter(
    (product) => product.name === movement.product,
  );

  return matches.length === 1
    ? matches[0]
    : undefined;
}
