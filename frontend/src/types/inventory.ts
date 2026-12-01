
export type Product = {
  id: number;
  name: string;
  sku: string;
  category: string;
  stock: number;
  minimum: number;
  price: number;
  costPrice?: number;
  ean?: string | null;
  description?: string | null;
  active?: boolean;
  status: "Em estoque" | "Abaixo do mínimo" | "Sem estoque" | "Inativo";
};


export type Movement = {
  id: number;
  productId?: number;
  product: string;
  type: "Entrada" | "Saída" | "Correção";
  quantity: number;
  date: string;
  before: number;
  after: number;
  note?: string;
  correctionOf?: number;
  corrected?: boolean;
};


export type ProductFormState = {
  name: string;
  sku: string;
  category: string;
  ean: string;
  description: string;
  minimum: string;
  price: string;
  costPrice: string;
};

export type MovementFormState = {
  productId: string;
  type: string;
  quantity: string;
};

export type CorrectionFormState = {
  quantity: string;
  reason: string;
};
