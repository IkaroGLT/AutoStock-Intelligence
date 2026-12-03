
import { useEffect, useState } from "react";
import {
  AlertTriangle,
  CalendarDays,
  Package,
  RefreshCw,
  TrendingUp,
} from "lucide-react";

import { listarPrevisoes } from "../services/forecast";

import type {
  ListaPrevisoesResponse,
  ResultadoPrevisao,
  StatusReposicao,
} from "../types/forecast";

function formatarNumero(valor: number): string {
  return new Intl.NumberFormat("pt-BR", {
    maximumFractionDigits: 1,
  }).format(valor);
}

function formatarData(data: string): string {
  if (!data) return "Não disponível";

  const [ano, mes, dia] = data.split("-");

  if (!ano || !mes || !dia) return data;

  return `${dia}/${mes}/${ano}`;
}

function obterClasseStatus(status: StatusReposicao): string {
  switch (status) {
    case "REPOR":
      return "bad";
    case "ATENCAO":
      return "warning";
    case "OK":
      return "good";
    default:
      return "pending";
  }
}

function obterNomeStatus(status: StatusReposicao): string {
  switch (status) {
    case "REPOR":
      return "Reposição recomendada";
    case "ATENCAO":
      return "Atenção";
    case "OK":
      return "Estoque adequado";
    default:
      return "Indisponível";
  }
}

function CartaoPrevisao({
  resultado,
}: {
  resultado: ResultadoPrevisao;
}) {
  const { produto } = resultado;

  const estoque = resultado.estoque;
  const previsao = resultado.previsao;
  const reposicao = resultado.reposicao;

  if (
    resultado.previsao_disponivel === false ||
    !estoque ||
    !previsao ||
    !reposicao
  ) {
    return (
      <article
        className="panel"
        style={{
          display: "grid",
          gap: 14,
          alignContent: "start",
        }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "flex-start",
            gap: 10,
          }}
        >
          <div
            style={{
              display: "flex",
              gap: 10,
              minWidth: 0,
            }}
          >
            <span className="stat-icon">
              <Package />
            </span>

            <div style={{ minWidth: 0 }}>
              <h3
                style={{
                  margin: "3px 0 5px",
                  fontSize: 13,
                }}
              >
                {produto.nome}
              </h3>

              <small className="muted">
                {produto.sku}
              </small>
            </div>
          </div>

          <span className="status-pill pending">
            Indisponível
          </span>
        </div>

        <div
          style={{
            background: "rgba(255, 180, 80, 0.08)",
            borderRadius: 9,
            padding: 12,
            display: "flex",
            gap: 9,
            alignItems: "flex-start",
          }}
        >
          <AlertTriangle
            size={17}
            color="#efc45e"
            style={{ flexShrink: 0 }}
          />

          <div>
            <strong
              style={{
                display: "block",
                fontSize: 11,
                marginBottom: 5,
              }}
            >
              Não foi possível gerar a previsão
            </strong>

            <p
              style={{
                margin: 0,
                fontSize: 11,
                lineHeight: 1.6,
                color: "#c5c5c9",
              }}
            >
              {resultado.erro?.mensagem ??
                "Não existem dados suficientes para gerar a previsão deste produto."}
            </p>
          </div>
        </div>

        <small className="muted">
          SKU demonstrativo:{" "}
          {resultado.associacao_demonstrativa.sku_modelo}
        </small>

        {resultado.erro?.codigo && (
          <small className="muted">
            Código do erro: {resultado.erro.codigo}
          </small>
        )}
      </article>
    );
  }

  return (
    <article
      className="panel"
      style={{
        display: "grid",
        gap: 16,
        alignContent: "start",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-start",
          gap: 10,
        }}
      >
        <div
          style={{
            display: "flex",
            gap: 10,
            minWidth: 0,
          }}
        >
          <span className="stat-icon">
            <Package />
          </span>

          <div style={{ minWidth: 0 }}>
            <h3
              style={{
                margin: "3px 0 5px",
                fontSize: 13,
              }}
            >
              {produto.nome}
            </h3>

            <small className="muted">
              {produto.sku}
            </small>
          </div>
        </div>

        <span
          className={`status-pill ${obterClasseStatus(reposicao.status)}`}
        >
          {obterNomeStatus(reposicao.status)}
        </span>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: 10,
        }}
      >
        <div>
          <small className="muted">
            Demanda prevista
          </small>

          <strong
            style={{
              display: "block",
              fontSize: 23,
              marginTop: 5,
            }}
          >
            {formatarNumero(previsao.total_estimado)}
          </strong>

          <small className="muted">
            unidades
          </small>
        </div>

        <div>
          <small className="muted">
            Estoque atual
          </small>

          <strong
            style={{
              display: "block",
              fontSize: 23,
              marginTop: 5,
            }}
          >
            {formatarNumero(estoque.quantidade_atual)}
          </strong>

          <small className="muted">
            Mínimo: {formatarNumero(estoque.estoque_minimo)}
          </small>
        </div>
      </div>

      <div
        style={{
          borderTop: "1px solid #33343a",
          paddingTop: 13,
          display: "flex",
          justifyContent: "space-between",
          gap: 10,
          alignItems: "center",
        }}
      >
        <div>
          <small className="muted">
            Quantidade sugerida
          </small>

          <strong
            style={{
              display: "block",
              fontSize: 18,
              marginTop: 4,
            }}
          >
            {reposicao.status === "INDISPONIVEL"
              ? "—"
              : `${formatarNumero(reposicao.quantidade_sugerida)} un.`}
          </strong>
        </div>

        <div style={{ textAlign: "right" }}>
          <small className="muted">
            Estoque projetado
          </small>

          <strong
            style={{
              display: "block",
              fontSize: 16,
              marginTop: 4,
              color:
                reposicao.estoque_projetado < 0
                  ? "#ff7777"
                  : "#48d47a",
            }}
          >
            {formatarNumero(reposicao.estoque_projetado)}
          </strong>
        </div>
      </div>

      <div
        style={{
          background: "#202125",
          borderRadius: 9,
          padding: 11,
        }}
      >
        <p
          style={{
            margin: 0,
            fontSize: 11,
            lineHeight: 1.6,
            color: "#c5c5c9",
          }}
        >
          {reposicao.mensagem}
        </p>
      </div>

      <small className="muted">
        SKU demonstrativo:{" "}
        {resultado.associacao_demonstrativa.sku_modelo}
      </small>
    </article>
  );
}

export function ForecastPanel() {
  const [dias, setDias] = useState(7);

  const [dados, setDados] =
    useState<ListaPrevisoesResponse | null>(null);

  const [carregando, setCarregando] = useState(true);

  const [erro, setErro] = useState<string | null>(null);

  const [atualizacao, setAtualizacao] = useState(0);

  useEffect(() => {
    let ativo = true;

    async function carregarPrevisoes() {
      setCarregando(true);
      setErro(null);

      try {
        const resposta = await listarPrevisoes(dias);

        if (ativo) {
          setDados(resposta);
        }
      } catch (error) {
        if (ativo) {
          setErro(
            error instanceof Error
              ? error.message
              : "Não foi possível carregar as previsões.",
          );
        }
      } finally {
        if (ativo) {
          setCarregando(false);
        }
      }
    }

    void carregarPrevisoes();

    return () => {
      ativo = false;
    };
  }, [dias, atualizacao]);

  const resultados = dados?.resultados ?? [];

  const totalReposicao = resultados.filter(
    (item) => item.reposicao?.status === "REPOR",
  ).length;

  const totalAtencao = resultados.filter(
    (item) => item.reposicao?.status === "ATENCAO",
  ).length;

  const ultimaDataHistorico = resultados.find(
    (item) => item.previsao?.ultima_data_historico,
  )?.previsao?.ultima_data_historico;

  return (
    <section
      className="panel"
      style={{ marginTop: 16 }}
    >
      <div
        className="panel-heading"
        style={{ flexWrap: "wrap" }}
      >
        <div className="panel-title">
          <TrendingUp className="gold-icon" />

          <div>
            <h3>Previsão de demanda e reposição</h3>

            <small>
              Estimativas de consumo e recomendações de estoque.
            </small>
          </div>
        </div>

        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 9,
            flexWrap: "wrap",
          }}
        >
          <select
            className="compact-select"
            value={dias}
            onChange={(event) =>
              setDias(Number(event.target.value))
            }
            aria-label="Horizonte da previsão"
          >
            <option value={7}>Próximos 7 dias</option>
            <option value={14}>Próximos 14 dias</option>
          </select>

          <button
            className="btn btn-outline"
            onClick={() =>
              setAtualizacao((valor) => valor + 1)
            }
            disabled={carregando}
          >
            <RefreshCw
              size={14}
              className={carregando ? "animate-spin" : ""}
            />
            Atualizar
          </button>
        </div>
      </div>

      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          gap: 18,
          marginBottom: 17,
        }}
      >
        <span
          className="muted"
          style={{ fontSize: 11 }}
        >
          <CalendarDays
            size={13}
            style={{
              display: "inline",
              verticalAlign: "middle",
              marginRight: 5,
            }}
          />
          Horizonte: {dias} dias
        </span>

        {dados && (
          <>
            <span
              className="muted"
              style={{ fontSize: 11 }}
            >
              Produtos: {dados.total_produtos}
            </span>

            <span
              style={{ fontSize: 11, color: "#ff7777" }}
            >
              Reposição: {totalReposicao}
            </span>

            <span
              style={{ fontSize: 11, color: "#efc45e" }}
            >
              Atenção: {totalAtencao}
            </span>
          </>
        )}
      </div>

      {carregando && (
        <div className="empty-state">
          <RefreshCw size={25} />
          <span>Carregando previsões de demanda...</span>
        </div>
      )}

      {!carregando && erro && (
        <div className="empty-state">
          <AlertTriangle size={28} />

          <span>{erro}</span>

          <button
            className="btn btn-outline"
            onClick={() =>
              setAtualizacao((valor) => valor + 1)
            }
          >
            Tentar novamente
          </button>
        </div>
      )}

      {!carregando && !erro && resultados.length === 0 && (
        <div className="empty-state">
          <Package size={28} />
          <span>
            Nenhuma previsão disponível para os produtos cadastrados.
          </span>
        </div>
      )}

      {!carregando && !erro && resultados.length > 0 && (
        <>
          <div
            style={{
              display: "grid",
              gridTemplateColumns:
                "repeat(auto-fit, minmax(min(100%, 260px), 1fr))",
              gap: 14,
            }}
          >
            {resultados.map((resultado) => (
              <CartaoPrevisao
                key={resultado.produto.id}
                resultado={resultado}
              />
            ))}
          </div>

          <div
            style={{
              marginTop: 16,
              padding: 13,
              borderRadius: 10,
              background: "rgba(233,184,79,.08)",
              border: "1px solid rgba(233,184,79,.2)",
              display: "flex",
              gap: 10,
              alignItems: "flex-start",
            }}
          >
            <AlertTriangle
              size={17}
              color="#e9b84f"
              style={{ flexShrink: 0 }}
            />

            <div>
              <strong
                style={{
                  display: "block",
                  fontSize: 11,
                  marginBottom: 5,
                  color: "#efc45e",
                }}
              >
                Ambiente demonstrativo
              </strong>

              <p
                style={{
                  margin: 0,
                  fontSize: 10,
                  lineHeight: 1.6,
                  color: "#c5b17d",
                }}
              >
                As previsões utilizam dados sintéticos associados
                demonstrativamente aos produtos cadastrados.
                As recomendações são indicativas e não executam
                compras ou movimentações automáticas de estoque.
              </p>
            </div>
          </div>

          {dados?.avisos?.map((aviso, index) => (
            <p
              key={`${index}-${aviso}`}
              className="muted"
              style={{
                fontSize: 10,
                margin: "10px 0 0",
              }}
            >
              {aviso}
            </p>
          ))}

          <p
            className="muted"
            style={{
              fontSize: 10,
              marginTop: 12,
              textAlign: "right",
            }}
          >
            Última atualização do histórico:{" "}
            {formatarData(ultimaDataHistorico ?? "")}
          </p>
        </>
      )}
    </section>
  );
}
