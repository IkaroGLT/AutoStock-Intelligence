
import type {
  Dispatch,
  FormEvent,
  SetStateAction,
} from "react";

import {
  Check,
  Pencil,
  ShieldCheck,
} from "lucide-react";

import type {
  Product,
  ProductFormState,
} from "../types/inventory";

import type { UserRole } from "../types/api";

import { Field, Modal } from "./common";
import { money } from "../lib/format";

type ProductModal =
  | "view-product"
  | "product"
  | "edit-product"
  | "movement"
  | "correction"
  | "login"
  | null;

export function ProductDialogs({
  modal,
  selectedProduct,
  productForm,
  setProductForm,
  userRole,
  saving,
  onClose,
  onEditSelected,
  onSaveProduct,
}: {
  modal: ProductModal;
  selectedProduct: Product | undefined;
  productForm: ProductFormState;
  setProductForm: Dispatch<SetStateAction<ProductFormState>>;
  userRole: UserRole;
  saving: boolean;
  onClose: () => void;
  onEditSelected: (product: Product) => void;
  onSaveProduct: (event: FormEvent) => void;
}) {
  const isAdmin = userRole === "ADMIN";
  const editing = modal === "edit-product";

  const updateField = (
    field: keyof ProductFormState,
    value: string,
  ) => {
    setProductForm((current) => ({
      ...current,
      [field]: value,
    }));
  };

  return (
    <>
      {modal === "view-product" && selectedProduct && (
        <Modal
          title="Detalhes do produto"
          subtitle="Consulte as informações do item selecionado."
          onClose={onClose}
        >
          <div className="form-grid">
            {(
              [
                ["Identificador", String(selectedProduct.id)],
                ["Nome", selectedProduct.name],
                ["SKU", selectedProduct.sku],
                ["EAN", selectedProduct.ean || "Não informado"],
                ["Categoria", selectedProduct.category],
                [
                  "Descrição",
                  selectedProduct.description || "Não informada",
                ],
                ["Quantidade", `${selectedProduct.stock} un.`],
                [
                  "Estoque mínimo",
                  `${selectedProduct.minimum} un.`,
                ],
                [
                  "Preço de venda",
                  money(selectedProduct.price),
                ],
                ...(isAdmin
                  ? [
                      [
                        "Preço de custo",
                        money(selectedProduct.costPrice ?? 0),
                      ],
                    ]
                  : []),
                ["Situação", selectedProduct.status],
              ] as [string, string][]
            ).map(([label, value]) => (
              <div className="field" key={label}>
                <span>{label}</span>
                <strong>{value}</strong>
              </div>
            ))}

            <div className="form-actions">
              <button
                className="btn btn-ghost"
                onClick={onClose}
              >
                Fechar
              </button>

              <button
                className="btn btn-primary"
                onClick={() => onEditSelected(selectedProduct)}
              >
                <Pencil size={16} />
                Editar produto
              </button>
            </div>
          </div>
        </Modal>
      )}

      {(modal === "product" || modal === "edit-product") && (
        <Modal
          title={editing ? "Editar produto" : "Cadastrar produto"}
          subtitle={
            editing
              ? "Atualize os dados cadastrais do item."
              : "Adicione um novo item ao catálogo."
          }
          onClose={onClose}
        >
          <form onSubmit={onSaveProduct} className="form-grid">
            <Field label="Nome do produto">
              <input
                required
                maxLength={160}
                value={productForm.name}
                onChange={(e) =>
                  updateField("name", e.target.value)
                }
                placeholder="Ex.: Jogo educativo"
              />
            </Field>

            <Field label="SKU">
              <input
                required
                maxLength={80}
                value={productForm.sku}
                onChange={(e) =>
                  updateField("sku", e.target.value)
                }
                placeholder="Ex.: JOG-001"
              />
            </Field>

            <Field label="EAN / Código de barras">
              <input
                maxLength={30}
                value={productForm.ean}
                onChange={(e) =>
                  updateField("ean", e.target.value)
                }
                placeholder="Opcional"
              />
            </Field>

            <Field label="Categoria">
              <input
                required
                maxLength={100}
                value={productForm.category}
                onChange={(e) =>
                  updateField("category", e.target.value)
                }
                placeholder="Ex.: Brinquedos educativos"
              />
            </Field>

            <Field label="Descrição">
              <textarea
                maxLength={1000}
                value={productForm.description}
                onChange={(e) =>
                  updateField("description", e.target.value)
                }
                placeholder="Descrição opcional do produto"
                rows={3}
              />
            </Field>

            <Field label="Estoque mínimo">
              <input
                type="number"
                min="0"
                step="1"
                required
                value={productForm.minimum}
                onChange={(e) =>
                  updateField("minimum", e.target.value)
                }
              />
            </Field>

            {isAdmin && (
              <>
                <Field label="Preço de venda (R$)">
                  <input
                    type="number"
                    min="0"
                    step="0.01"
                    value={productForm.price}
                    onChange={(e) =>
                      updateField("price", e.target.value)
                    }
                    placeholder="0,00"
                  />
                </Field>

                <Field label="Preço de custo (R$)">
                  <input
                    type="number"
                    min="0"
                    step="0.01"
                    value={productForm.costPrice}
                    onChange={(e) =>
                      updateField("costPrice", e.target.value)
                    }
                    placeholder="0,00"
                  />
                </Field>
              </>
            )}

            <div className="info-note">
              <ShieldCheck size={17} />

              {editing
                ? "O saldo atual não é alterado pelo cadastro do produto. Utilize Movimentações para modificar o estoque."
                : "O produto será cadastrado com saldo inicial zero. As entradas de estoque serão registradas em Movimentações."}
            </div>

            <div className="form-actions">
              <button
                type="button"
                className="btn btn-ghost"
                onClick={onClose}
                disabled={saving}
              >
                Cancelar
              </button>

              <button
                type="submit"
                className="btn btn-primary"
                disabled={saving}
              >
                <Check size={16} />

                {saving
                  ? "Salvando..."
                  : editing
                    ? "Salvar alterações"
                    : "Salvar produto"}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
