import { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  CalendarDays,
  ClipboardList,
  CloudUpload,
  FileSpreadsheet,
  Package,
  RefreshCw,
  TrendingUp,
} from "lucide-react";

import { Empty, PageHeader } from "../components/common";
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
  const { produto, estoque, previsao, reposicao } = resultado;

  const previsaoDisponivel =
    resultado.previsao_disponivel !== false &&
    Boolean(estoque && previsao && reposicao);

  if (!previsaoDisponivel || !estoque || !previsao || !reposicao) {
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
          <div style={{ display: "flex", gap: 10, minWidth: 0 }}>
            <span className="stat-icon">
              <Package />
            </span>

            <div style={{ minWidth: 0 }}>
              <h3 style={{ margin: "3px 0 5px", fontSize: 13 }}>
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
        <div style={{ display: "flex", gap: 10, minWidth: 0 }}>
          <span className="stat-icon">
            <Package />
          </span>

          <div style={{ minWidth: 0 }}>
            <h3 style={{ margin: "3px 0 5px", fontSize: 13 }}>
              {produto.nome}
            </h3>

            <small className="muted">
              {produto.sku}
            </small>
          </div>
        </div>

        <span className={`status-pill ${obterClasseStatus(reposicao.status)}`}>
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
          <small className="muted">Demanda prevista</small>

          <strong
            style={{
              display: "block",
              fontSize: 23,
              marginTop: 5,
            }}
          >
            {formatarNumero(previsao.total_estimado)}
          </strong>

          <small className="muted">unidades</small>
        </div>

        <div>
          <small className="muted">Estoque atual</small>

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
          <small className="muted">Quantidade sugerida</small>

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
          <small className="muted">Estoque projetado</small>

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
        SKU demonstrativo: {resultado.associacao_demonstrativa.sku_modelo}
      </small>
    </article>
  );
}

export function AutomationPage({
  onToast,
}: {
  onToast: (message: string) => void;
}) {
  const [file, setFile] = useState<File | null>(null);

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
    <>
      <PageHeader
        eyebrow="PROCESSOS AUTOMATIZADOS"
        title="Automação e Alertas"
        subtitle="Acompanhe importações, sincronizações e previsões de demanda."
      />

      <div className="automation-grid">
        <section className="panel import-panel">
          <div className="panel-title">
            <FileSpreadsheet className="gold-icon" />

            <div>
              <h3>Importar planilha</h3>
              <small>Carregue arquivos CSV ou XLSX.</small>
            </div>
          </div>

          <label className="upload-zone">
            <CloudUpload size={31} />

            <b>
              {file
                ? file.name
                : "Arraste sua planilha ou clique para selecionar"}
            </b>

            <small>Formatos aceitos: .CSV e .XLSX</small>

            <input
              type="file"
              accept=".csv,.xlsx"
              onChange={(e) =>
                setFile(e.target.files?.[0] ?? null)
              }
            />
          </label>

          <button
            className="btn btn-primary"
            disabled={!file}
            onClick={() =>
              onToast(
                "Arquivo selecionado. O processamento real será integrado na AS-06.",
              )
            }
          >
            Enviar para processamento
          </button>

          <p className="muted tiny-note">
            Demonstração visual: o arquivo não será enviado a um servidor.
          </p>
        </section>

        <section className="panel">
          <div className="panel-heading">
            <h3>Status das sincronizações</h3>

            <span className="status-pill pending">
              Preparado
            </span>
          </div>

          <div className="sync-row">
            <span className="sync-icon">
              <CloudUpload />
            </span>

            <div>
              <b>Importação de produtos</b>
              <small>Aguardando integração com API</small>
            </div>

            <span className="muted">—</span>
          </div>

          <div className="sync-row">
            <span className="sync-icon">
              <Activity />
            </span>

            <div>
              <b>Sincronização de estoque</b>
              <small>Aguardando integração com API</small>
            </div>

            <span className="muted">—</span>
          </div>

          <div className="sync-row">
            <span className="sync-icon">
              <ClipboardList />
            </span>

            <div>
              <b>Eventos processados</b>
              <small>Histórico demonstrativo</small>
            </div>

            <span className="muted">0</span>
          </div>
        </section>
      </div>

      <section className="panel" style={{ marginTop: 16 }}>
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
              onClick={() => setAtualizacao((valor) => valor + 1)}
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
          <span className="muted" style={{ fontSize: 11 }}>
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
              <span className="muted" style={{ fontSize: 11 }}>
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
              onClick={() => setAtualizacao((valor) => valor + 1)}
            >
              Tentar novamente
            </button>
          </div>
        )}

        {!carregando && !erro && resultados.length === 0 && (
          <Empty text="Nenhuma previsão disponível para os produtos cadastrados." />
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
                style={{ fontSize: 10, margin: "10px 0 0" }}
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

      <section className="panel table-panel automation-events">
        <div className="panel-heading">
          <h3>Monitoramento de eventos</h3>

          <button
            className="text-link"
            onClick={() =>
              onToast(
                "Nenhuma falha registrada no ambiente demonstrativo.",
              )
            }
          >
            Ver exceções <ArrowRight size={14} />
          </button>
        </div>

        <Empty text="Nenhum evento processado até o momento. Os eventos aparecerão aqui após a integração da AS-06." />
      </section>
    </>
  );
}