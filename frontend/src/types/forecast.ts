export type StatusReposicao =
  | "REPOR"
  | "ATENCAO"
  | "OK"
  | "INDISPONIVEL";

export interface PrevisaoDiaria {
  data: string;
  quantidade_estimada: number;
}

export interface ProdutoPrevisao {
  id: number;
  sku: string;
  nome: string;
  categoria: string;
}

export interface AssociacaoDemonstrativa {
  sku_modelo: string;
  descricao?: string;
}

export interface EstoquePrevisao {
  quantidade_atual: number;
  estoque_minimo: number;
}

export interface DetalhePrevisao {
  produto_id: string;
  horizonte_dias: number;
  previsoes: PrevisaoDiaria[];
  total_estimado: number;
  versao_modelo: string;
  algoritmo: string;
  gerado_em: string;
  ultima_data_historico: string;
  dados_sinteticos: boolean;
  avisos: string[];
}

export interface ReposicaoPrevisao {
  status: StatusReposicao;
  mensagem: string;
  estoque_atual: number;
  estoque_minimo: number;
  demanda_prevista_horizonte: number;
  estoque_projetado: number;
  quantidade_sugerida: number;
  horizonte_dias: number;
  limitacoes: string[];
}

export interface ErroPrevisao {
  codigo: string;
  mensagem: string;
  detalhes: unknown;
}

export interface ResultadoPrevisao {
  produto: ProdutoPrevisao;
  associacao_demonstrativa: AssociacaoDemonstrativa;
  dados_sinteticos: boolean;

  previsao_disponivel?: boolean;
  erro?: ErroPrevisao;

  estoque?: EstoquePrevisao;
  previsao?: DetalhePrevisao;
  reposicao?: ReposicaoPrevisao;
}

export interface ListaPrevisoesResponse {
  total_produtos: number;
  horizonte_dias: number;
  dados_sinteticos: boolean;
  avisos: string[];
  resultados: ResultadoPrevisao[];
}