
import {
  Eye,
  Filter,
  Package,
  Pencil,
  Plus,
  Search,
} from "lucide-react";

import type { Product } from "../types/inventory";

import {
  Empty,
  PageHeader,
  Status,
} from "../components/common";

export function ProductsPage({
  products,
  query,
  setQuery,
  clearGlobalQuery,
  category,
  setCategory,
  status,
  setStatus,
  categories,
  loading,
  onAdd,
  onView,
  onEdit,
}: {
  products: Product[];
  query: string;
  setQuery: (value: string) => void;
  clearGlobalQuery: () => void;
  category: string;
  setCategory: (value: string) => void;
  status: string;
  setStatus: (value: string) => void;
  categories: string[];
  loading: boolean;
  onAdd: () => void;
  onView: (product: Product) => void;
  onEdit: (product: Product) => void;
}) {
  return (
    <>
      <PageHeader
        eyebrow="CATÁLOGO"
        title="Produtos"
        subtitle="Gerencie os produtos cadastrados no seu estoque."
        action={
          <button
            className="btn btn-primary"
            onClick={onAdd}
            disabled={loading}
          >
            <Plus size={16} />
            Cadastrar produto
          </button>
        }
      />

      <section className="panel table-panel">
        <div className="toolbar">
          <div className="filter-search">
            <Search size={17} />

            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Pesquisar por nome ou SKU..."
            />
          </div>

          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
          >
            <option value="Todas">Todas</option>

            {categories.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>

          <select
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="Todas">Todas</option>
            <option value="Em estoque">Em estoque</option>
            <option value="Abaixo do mínimo">
              Abaixo do mínimo
            </option>
            <option value="Sem estoque">Sem estoque</option>
            <option value="Inativo">Inativo</option>
          </select>

          <button
            className="btn btn-outline"
            onClick={() => {
              setQuery("");
              clearGlobalQuery();
              setCategory("Todas");
              setStatus("Todas");
            }}
          >
            <Filter size={15} />
            Limpar
          </button>
        </div>

        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Produto</th>
                <th>SKU</th>
                <th>Categoria</th>
                <th>Quantidade</th>
                <th>Estoque mínimo</th>
                <th>Status</th>
                <th>Ações</th>
              </tr>
            </thead>

            <tbody>
              {!loading &&
                products.map((product) => (
                  <tr key={product.id}>
                    <td>
                      <div className="product-cell">
                        <span className="product-thumb">
                          <Package size={17} />
                        </span>

                        <b>{product.name}</b>
                      </div>
                    </td>

                    <td className="muted">
                      {product.sku}
                    </td>

                    <td>{product.category}</td>

                    <td>
                      <b>{product.stock} un.</b>
                    </td>

                    <td>{product.minimum} un.</td>

                    <td>
                      <Status status={product.status} />
                    </td>

                    <td>
                      <button
                        className="table-icon"
                        onClick={() => onView(product)}
                        aria-label={`Ver produto ${product.name} (${product.sku})`}
                      >
                        <Eye size={16} />
                      </button>

                      <button
                        className="table-icon"
                        onClick={() => onEdit(product)}
                        aria-label={`Editar produto ${product.name} (${product.sku})`}
                      >
                        <Pencil size={16} />
                      </button>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>

          {loading ? (
            <Empty text="Carregando produtos da API..." />
          ) : products.length === 0 ? (
            <Empty text="Nenhum produto encontrado com esses filtros." />
          ) : null}
        </div>

        <div className="table-footer">
          Exibindo <b>{products.length}</b> produto(s) • Dados da API
        </div>
      </section>
    </>
  );
}
