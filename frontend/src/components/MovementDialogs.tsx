
import { useEffect, useState } from "react";
import type { Dispatch, FormEvent, SetStateAction } from "react";
import { AlertTriangle, Check, ShieldCheck } from "lucide-react";
import type {
  CorrectionFormState,
  Movement,
  MovementFormState,
  Product,
} from "../types/inventory";
import {
  previewCorrection,
  type CorrectionPreview,
} from "../services/movements";
import { Field, Modal } from "./common";

type PreviewState = {
  key: string;
  data?: CorrectionPreview;
  error?: string;
};

export function MovementDialogs({
  modal,
  products,
  movementForm,
  setMovementForm,
  correctionForm,
  setCorrectionForm,
  selectedMovement,
  correctingProduct,
  onClose,
  onSaveMovement,
  onSaveCorrection,
}: {
  modal:
    | "view-product"
    | "product"
    | "edit-product"
    | "movement"
    | "correction"
    | "login"
    | null;
  products: Product[];
  movementForm: MovementFormState;
  setMovementForm: Dispatch<SetStateAction<MovementFormState>>;
  correctionForm: CorrectionFormState;
  setCorrectionForm: Dispatch<SetStateAction<CorrectionFormState>>;
  selectedMovement: Movement | null;
  correctingProduct: Product | undefined;
  onClose: () => void;
  onSaveMovement: (event: FormEvent) => void;
  onSaveCorrection: (event: FormEvent, saldoEsperado: number) => void;
}) {
  const [previewState, setPreviewState] = useState<PreviewState | null>(null);

  const movementId = selectedMovement?.id;
  const quantityText = correctionForm.quantity.trim();
  const quantity = Number(quantityText);

  const validQuantity =
    quantityText !== "" &&
    Number.isInteger(quantity) &&
    quantity >= 0;

  const previewKey = `${movementId}:${quantityText}`;

  const shouldFetchPreview =
    modal === "correction" &&
    movementId !== undefined &&
    validQuantity;

  useEffect(() => {
    if (!shouldFetchPreview || movementId === undefined) {
      return;
    }

    let cancelled = false;

    async function loadPreview() {
      try {
        const result = await previewCorrection(movementId!, quantity);

        if (!cancelled) {
          setPreviewState({
            key: previewKey,
            data: result,
          });
        }
      } catch (error) {
        if (!cancelled) {
          setPreviewState({
            key: previewKey,
            error:
              error instanceof Error
                ? error.message
                : "Não foi possível consultar a prévia da correção.",
          });
        }
      }
    }

    void loadPreview();

    return () => {
      cancelled = true;
    };
  }, [shouldFetchPreview, movementId, quantity, previewKey]);

  const currentPreview =
    previewState?.key === previewKey ? previewState : null;

  const correctionPreview = currentPreview?.data ?? null;

  const previewLoading =
    shouldFetchPreview && currentPreview === null;

  const previewError = !validQuantity && quantityText !== ""
    ? "Informe uma quantidade inteira igual ou maior que zero."
    : currentPreview?.error ??
      (correctionPreview && !correctionPreview.permitida
        ? "A API não permite essa correção. Verifique a movimentação e a quantidade informada."
        : "");

  function handleCorrectionSubmit(event: FormEvent) {
    event.preventDefault();

    if (
      !correctionPreview ||
      !correctionPreview.permitida ||
      previewLoading
    ) {
      return;
    }

    onSaveCorrection(event, correctionPreview.saldo_atual);
  }

  return (
    <>
      {modal === "movement" && (
        <Modal
          title="Nova movimentação"
          subtitle="Registre uma entrada ou saída de estoque."
          onClose={onClose}
        >
          <form onSubmit={onSaveMovement} className="form-grid">
            <Field label="Produto">
              <select
                required
                value={movementForm.productId}
                onChange={(event) =>
                  setMovementForm({
                    ...movementForm,
                    productId: event.target.value,
                  })
                }
              >
                {products.map((product) => (
                  <option key={product.id} value={String(product.id)}>
                    {product.name} — {product.sku}
                  </option>
                ))}
              </select>
            </Field>

            <Field label="Tipo de movimentação">
              <select
                value={movementForm.type}
                onChange={(event) =>
                  setMovementForm({
                    ...movementForm,
                    type: event.target.value,
                  })
                }
              >
                <option>Entrada</option>
                <option>Saída</option>
              </select>
            </Field>

            <Field label="Quantidade">
              <input
                type="number"
                min="1"
                step="1"
                required
                value={movementForm.quantity}
                onChange={(event) =>
                  setMovementForm({
                    ...movementForm,
                    quantity: event.target.value,
                  })
                }
              />
            </Field>

            <div className="info-note">
              <ShieldCheck size={17} />
              A API validará as regras de estoque antes de registrar a
              movimentação.
            </div>

            <div className="form-actions">
              <button
                type="button"
                className="btn btn-ghost"
                onClick={onClose}
              >
                Cancelar
              </button>

              <button className="btn btn-primary">
                <Check size={16} /> Confirmar
              </button>
            </div>
          </form>
        </Modal>
      )}

      {modal === "correction" && selectedMovement && (
        <Modal
          title="Corrigir lançamento"
          subtitle="Ajuste uma entrada registrada incorretamente."
          onClose={onClose}
        >
          <form onSubmit={handleCorrectionSubmit} className="form-grid">
            <div className="correction-summary">
              <span>Movimentação original #{selectedMovement.id}</span>
              <b>{selectedMovement.product}</b>
              <small>
                Quantidade originalmente lançada:{" "}
                <strong>
                  {Math.abs(selectedMovement.quantity)} un.
                </strong>
              </small>
            </div>

            <Field label="Quantidade correta">
              <input
                type="number"
                min="0"
                step="1"
                required
                value={correctionForm.quantity}
                onChange={(event) =>
                  setCorrectionForm({
                    ...correctionForm,
                    quantity: event.target.value,
                  })
                }
              />
            </Field>

            <Field label="Justificativa obrigatória">
              <textarea
                required
                rows={3}
                value={correctionForm.reason}
                onChange={(event) =>
                  setCorrectionForm({
                    ...correctionForm,
                    reason: event.target.value,
                  })
                }
                placeholder="Explique o motivo da correção..."
              />
            </Field>

            <div className="projection">
              <div>
                <small>Diferença</small>
                <b>
                  {previewLoading
                    ? "Consultando..."
                    : correctionPreview
                      ? `${correctionPreview.diferenca > 0 ? "+" : ""}${correctionPreview.diferenca} un.`
                      : "—"}
                </b>
              </div>

              <div>
                <small>Saldo projetado</small>
                <b>
                  {previewLoading
                    ? "Consultando..."
                    : correctionPreview
                      ? `${correctionPreview.saldo_projetado} un.`
                      : correctingProduct
                        ? "Aguardando prévia"
                        : "Produto não identificado"}
                </b>
              </div>
            </div>

            {previewError && (
              <div className="info-note">
                <AlertTriangle size={17} />
                {previewError}
              </div>
            )}

            {!previewError && correctionPreview?.permitida && (
              <div className="info-note">
                <ShieldCheck size={17} />
                Prévia validada pela API. Saldo atual:{" "}
                <strong>{correctionPreview.saldo_atual} un.</strong>
              </div>
            )}

            <div className="info-note">
              <AlertTriangle size={17} />
              A correção será registrada como um novo evento, preservando o
              lançamento original e as movimentações posteriores.
            </div>

            <div className="form-actions">
              <button
                type="button"
                className="btn btn-ghost"
                onClick={onClose}
              >
                Cancelar
              </button>

              <button
                className="btn btn-primary"
                disabled={
                  previewLoading ||
                  !correctionPreview ||
                  !correctionPreview.permitida
                }
              >
                <Check size={16} /> Confirmar correção
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
