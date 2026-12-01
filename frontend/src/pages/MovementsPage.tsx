import { useState } from "react";
import { Plus } from "lucide-react";
import type { Movement } from "../types/inventory";
import { PageHeader } from "../components/common";
import { MovementTable } from "../components/MovementTable";

type MovementFilter = "Todas" | Movement["type"];

export function MovementsPage({
  movements,
  onAdd,
  onCorrect,
}: {
  movements: Movement[];
  onAdd: () => void;
  onCorrect: (m: Movement) => void;
}) {
  const [filter, setFilter] = useState<MovementFilter>("Todas");

  const rows = movements.filter(
    (movement) => filter === "Todas" || movement.type === filter,
  );

  const correctedMovementIds = new Set(
    movements
      .filter((movement) => movement.corrected)
      .map((movement) => movement.id),
  );

  return (
    <>
      <PageHeader
        eyebrow="HISTÓRICO OPERACIONAL"
        title="Movimentações"
        subtitle="Registre e consulte entradas, saídas e correções de estoque."
        action={
          <button className="btn btn-primary" onClick={onAdd}>
            <Plus size={16} /> Nova movimentação
          </button>
        }
      />

      <section className="panel table-panel">
        <div className="toolbar">
          <div>
            <h3>Histórico de movimentações</h3>
            <small className="muted">
              Consulte os lançamentos e suas alterações.
            </small>
          </div>

          <select
            value={filter}
            onChange={(event) =>
              setFilter(event.target.value as MovementFilter)
            }
          >
            <option value="Todas">Todas</option>
            <option value="Entrada">Entrada</option>
            <option value="Saída">Saída</option>
            <option value="Correção">Correção</option>
          </select>
        </div>

        <div className="table-scroll">
          <MovementTable
            movements={rows}
            onCorrect={onCorrect}
            correctedMovementIds={correctedMovementIds}
          />
        </div>

        <div className="table-footer">
          Correções são registradas como novos eventos; o lançamento
          original é preservado.
        </div>
      </section>
    </>
  );
}