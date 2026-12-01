
import "./App.css";

import {
  lazy,
  Suspense,
  useState,
  useMemo,
  useEffect,
} from "react";
import type { FormEvent, ReactNode } from "react";

import {
  ArrowLeftRight,
  Bell,
  Boxes,
  ChartNoAxesCombined,
  Check,
  LayoutDashboard,
  LogOut,
  Menu,
  Package,
  Search,
  Settings,
  Users,
  X,
  Zap,
} from "lucide-react";

import type {
  Movement,
  Product,
  ProductFormState,
} from "./types/inventory";
import type { Page } from "./types/navigation";
import type {
  ApiUser,
  LoginRequest,
  LoginResponse,
} from "./types/api";

import {
  normalizeSku,
  resolveMovementProduct,
  validateProduct,
} from "./lib/inventory";

import { PageHeader } from "./components/common";
import { ProductDialogs } from "./components/ProductDialogs";
import { MovementDialogs } from "./components/MovementDialogs";

import { localDateValue } from "./lib/stock-history";

import { ProductsPage } from "./pages/ProductsPage";
import { StockPage } from "./pages/StockPage";
import { MovementsPage } from "./pages/MovementsPage";
import { AutomationPage } from "./pages/AutomationPage";
import { Login } from "./pages/Login";
import { UsersPage } from "./pages/UsersPage";

import { emptyProductForm } from "./data/demo";

import { apiRequest } from "./services/api";
import { authStorage } from "./services/authStorage";

import {
  createProduct,
  listProducts,
  updateProduct,
} from "./services/products";

import type { ProductPayload } from "./services/products";

import {
  createMovement,
  createCorrection,
  listMovements,
} from "./services/movements";

import type { MovementPayload } from "./services/movements";

// Gráficos são carregados quando o usuário abre a página,
// reduzindo o pacote inicial.
const Dashboard = lazy(() =>
  import("./pages/Dashboard").then((module) => ({
    default: module.Dashboard,
  })),
);

const ReportsPage = lazy(() =>
  import("./pages/ReportsPage").then((module) => ({
    default: module.ReportsPage,
  })),
);

function App() {
  // =========================================================
  // ESTADOS GERAIS
  // =========================================================

  const [page, setPage] = useState<Page>("Dashboard");

  // Produtos e movimentações são carregados pela API.
  const [products, setProducts] = useState<Product[]>([]);
  const [movements, setMovements] = useState<Movement[]>([]);

  const [productsLoading, setProductsLoading] = useState(false);
  const [productSaving, setProductSaving] = useState(false);

  const [globalQuery, setGlobalQuery] = useState("");
  const [productQuery, setProductQuery] = useState("");
  const [category, setCategory] = useState("Todas");
  const [status, setStatus] = useState("Todas");

  const [modal, setModal] = useState<
    | "product"
    | "edit-product"
    | "view-product"
    | "movement"
    | "correction"
    | "login"
    | null
  >(null);

  const [selectedProductId, setSelectedProductId] =
    useState<number | null>(null);

  const [selectedMovement, setSelectedMovement] =
    useState<Movement | null>(null);

  const [notice, setNotice] = useState("");
  const [mobileMenu, setMobileMenu] = useState(false);

  // =========================================================
  // AUTENTICAÇÃO
  // =========================================================

  const [currentUser, setCurrentUser] =
    useState<ApiUser | null>(null);

  const [authLoading, setAuthLoading] = useState(true);
  const [authError, setAuthError] = useState("");

  // =========================================================
  // FORMULÁRIOS
  // =========================================================

  const [productForm, setProductForm] =
    useState<ProductFormState>({
      ...emptyProductForm,
    });

  const [movementForm, setMovementForm] = useState({
    productId: "",
    type: "Entrada",
    quantity: "1",
  });

  const [correctionForm, setCorrectionForm] = useState({
    quantity: "",
    reason: "",
  });

  // =========================================================
  // FILTROS E RELATÓRIOS
  // =========================================================

  const [period, setPeriod] = useState("Últimos 7 dias");

  const [referenceDate, setReferenceDate] = useState(() =>
    localDateValue(new Date()),
  );

  // =========================================================
  // FUNÇÕES AUXILIARES
  // =========================================================

  const toast = (message: string) => {
    setNotice(message);
    window.setTimeout(() => setNotice(""), 3200);
  };

  const selectedProduct = products.find(
    (product) => product.id === selectedProductId,
  );

  const correctingProduct = selectedMovement
    ? resolveMovementProduct(products, selectedMovement)
    : undefined;

  const categories = useMemo(
    () =>
      Array.from(
        new Set(
          products
            .map((product) => product.category.trim())
            .filter(Boolean),
        ),
      ).sort((a, b) => a.localeCompare(b, "pt-BR")),
    [products],
  );

  // =========================================================
  // SINCRONIZAÇÃO COM A API
  // =========================================================

  async function refreshInventory() {
    const [updatedProducts, updatedMovements] =
      await Promise.all([
        listProducts(),
        listMovements(),
      ]);

    setProducts(updatedProducts);
    setMovements(updatedMovements);

    setMovementForm((current) => ({
      ...current,
      productId:
        current.productId ||
        (updatedProducts.length > 0
          ? String(updatedProducts[0].id)
          : ""),
    }));
  }

  // =========================================================
  // RESTAURAÇÃO DA SESSÃO
  // =========================================================

  useEffect(() => {
    let active = true;

    async function restoreSession() {
      const token = authStorage.getToken();

      if (!token) {
        if (active) {
          setAuthLoading(false);
        }
        return;
      }

      try {
        const user = await apiRequest<ApiUser>("/auth/me");

        if (active) {
          setCurrentUser(user);
          setAuthError("");
        }
      } catch (error) {
        if (active) {
          setCurrentUser(null);

          // Um token inválido ou expirado deve ser descartado.
          // Falhas de rede não devem apagar automaticamente
          // um token que ainda pode ser válido.
          if (
            typeof error === "object" &&
            error !== null &&
            "status" in error &&
            error.status === 401
          ) {
            authStorage.clearToken();
          }

          setAuthError(
            "Não foi possível restaurar sua sessão. Entre novamente.",
          );
        }
      } finally {
        if (active) {
          setAuthLoading(false);
        }
      }
    }

    restoreSession();

    return () => {
      active = false;
    };
  }, []);

  // =========================================================
  // CARREGAMENTO DOS PRODUTOS E MOVIMENTAÇÕES PELA API
  // =========================================================

  useEffect(() => {
    let active = true;

    async function loadInventory() {
      if (!currentUser) {
        setProducts([]);
        setMovements([]);
        setProductsLoading(false);
        return;
      }

      setProductsLoading(true);

      try {
        const [resultProducts, resultMovements] =
          await Promise.all([
            listProducts(),
            listMovements(),
          ]);

        if (!active) return;

        setProducts(resultProducts);
        setMovements(resultMovements);

        setMovementForm((current) => ({
          ...current,
          productId:
            current.productId ||
            (resultProducts.length > 0
              ? String(resultProducts[0].id)
              : ""),
        }));
      } catch (error) {
        if (!active) return;

        const message =
          error instanceof Error
            ? error.message
            : "Não foi possível carregar os dados do estoque.";

        toast(message);
      } finally {
        if (active) {
          setProductsLoading(false);
        }
      }
    }

    loadInventory();

    return () => {
      active = false;
    };
  }, [currentUser]);

  // =========================================================
  // TRATAMENTO DE SESSÃO EXPIRADA
  // =========================================================

  useEffect(() => {
    function handleUnauthorized() {
      authStorage.clearToken();
      setCurrentUser(null);
      setProducts([]);
      setMovements([]);

      setAuthError(
        "Sua sessão expirou. Entre novamente para continuar.",
      );
    }

    window.addEventListener(
      "autostock:unauthorized",
      handleUnauthorized,
    );

    return () => {
      window.removeEventListener(
        "autostock:unauthorized",
        handleUnauthorized,
      );
    };
  }, []);

  // =========================================================
  // LOGIN
  // =========================================================

  async function handleLogin(credentials: LoginRequest) {
    const response = await apiRequest<LoginResponse>(
      "/auth/login",
      {
        method: "POST",
        auth: false,
        body: JSON.stringify(credentials),
      },
    );

    authStorage.setToken(response.access_token);
    setCurrentUser(response.user);
    setAuthError("");

    toast(`Bem-vindo ao AutoStock, ${response.user.nome}!`);
  }

  // =========================================================
  // LOGOUT
  // =========================================================

  function handleLogout() {
    authStorage.clearToken();

    setCurrentUser(null);
    setProducts([]);
    setMovements([]);
    setAuthError("");

    setPage("Dashboard");
    setMobileMenu(false);
    setModal(null);

    toast("Sessão encerrada com sucesso.");
  }

  // =========================================================
  // PRODUTOS
  // =========================================================

  function openProductForm(product?: Product) {
    setSelectedProductId(product?.id ?? null);

    setProductForm(
      product
        ? {
            name: product.name,
            sku: product.sku,
            category: product.category,
            ean: product.ean ?? "",
            description: product.description ?? "",
            minimum: String(product.minimum),
            price: String(product.price),
            costPrice: String(product.costPrice ?? 0),
          }
        : { ...emptyProductForm },
    );

    setModal(product ? "edit-product" : "product");
  }

  function viewProduct(product: Product) {
    setSelectedProductId(product.id);
    setModal("view-product");
  }

  async function saveProduct(e: FormEvent) {
    e.preventDefault();

    if (productSaving) return;

    const editing = modal === "edit-product";
    const isAdmin = currentUser?.papel === "ADMIN";

    if (editing && !selectedProduct) {
      toast("Produto não encontrado.");
      return;
    }

    const validationError = validateProduct(
      productForm,
      products,
      editing ? selectedProduct?.id ?? null : null,
      isAdmin,
    );

    if (validationError) {
      toast(validationError);
      return;
    }

    const payload: ProductPayload = {
      nome: productForm.name.trim(),
      sku: normalizeSku(productForm.sku),
      categoria: productForm.category.trim(),
      ean: productForm.ean.trim() || null,
      descricao: productForm.description.trim() || null,
      estoque_minimo: Number(productForm.minimum),

      // Somente ADMIN pode enviar os valores comerciais.
      ...(isAdmin
        ? {
            preco_venda_centavos: Math.round(
              Number(productForm.price || "0") * 100,
            ),
            preco_custo_centavos: Math.round(
              Number(productForm.costPrice || "0") * 100,
            ),
          }
        : {}),
    };

    setProductSaving(true);

    try {
      if (editing && selectedProduct) {
        await updateProduct(selectedProduct.id, payload);
      } else {
        await createProduct(payload);
      }

      // Recarrega os dados oficiais para evitar divergência
      // entre o estado local e o banco de dados.
      const updatedProducts = await listProducts();

      setProducts(updatedProducts);

      setProductForm({ ...emptyProductForm });
      setSelectedProductId(null);
      setModal(null);

      toast(
        editing
          ? "Produto atualizado com sucesso!"
          : "Produto cadastrado com sucesso!",
      );
    } catch (error) {
      const message =
        error instanceof Error
          ? error.message
          : "Não foi possível salvar o produto.";

      toast(message);
    } finally {
      setProductSaving(false);
    }
  }

  // =========================================================
  // MOVIMENTAÇÕES
  // =========================================================

  async function saveMovement(e: FormEvent) {
    e.preventDefault();

    const qty = Number(movementForm.quantity);

    if (!Number.isInteger(qty) || qty <= 0) {
      return toast(
        "Informe uma quantidade inteira e positiva.",
      );
    }

    const product = products.find(
      (p) => p.id === Number(movementForm.productId),
    );

    if (!product) {
      return toast("Selecione um produto válido.");
    }

    if (
      movementForm.type === "Saída" &&
      product.stock < qty
    ) {
      return toast("Estoque insuficiente para essa saída.");
    }

    const payload: MovementPayload = {
      produto_id: product.id,
      tipo: movementForm.type === "Entrada"
        ? "ENTRADA"
        : "SAIDA",
      quantidade: qty,
      motivo: "Movimentação manual pela interface",
    };

    try {
      await createMovement(payload);

      // Atualiza produtos e histórico a partir do backend.
      await refreshInventory();

      setModal(null);

      setMovementForm((current) => ({
        ...current,
        quantity: "1",
      }));

      toast("Movimentação registrada com sucesso!");
    } catch (error) {
      const message =
        error instanceof Error
          ? error.message
          : "Não foi possível registrar a movimentação.";

      toast(message);
    }
  }

  // =========================================================
  // ABERTURA DA CORREÇÃO
  // =========================================================

  function openCorrection(movement: Movement) {
    if (currentUser?.papel !== "ADMIN") {
      toast("Apenas administradores podem corrigir movimentações.");
      return;
    }

    if (movement.type !== "Entrada") {
      toast("Apenas entradas podem ser corrigidas.");
      return;
    }

    if (movement.corrected) {
      toast("Essa movimentação já foi corrigida.");
      return;
    }

    if (!resolveMovementProduct(products, movement)) {
      toast(
        "Não foi possível identificar o produto dessa movimentação com segurança.",
      );
      return;
    }

    setSelectedMovement(movement);

    setCorrectionForm({
      quantity: String(Math.abs(movement.quantity)),
      reason: "",
    });

    setModal("correction");
  }

  // =========================================================
  // CORREÇÃO DE MOVIMENTAÇÃO - RF-13
  // =========================================================

  async function saveCorrection(
    e: FormEvent,
    saldoEsperado: number,
  ) {
    e.preventDefault();

    if (!selectedMovement) {
      toast("Movimentação original não encontrada.");
      return;
    }

    if (currentUser?.papel !== "ADMIN") {
      toast("Você não tem permissão para corrigir movimentações.");
      return;
    }

    if (selectedMovement.type !== "Entrada") {
      toast("Apenas entradas podem ser corrigidas.");
      return;
    }

    if (selectedMovement.corrected) {
      toast("Essa entrada já foi corrigida.");
      return;
    }

    if (
      correctionForm.quantity.trim() === "" ||
      !correctionForm.reason.trim()
    ) {
      toast("Quantidade correta e justificativa são obrigatórias.");
      return;
    }

    const correct = Number(correctionForm.quantity);

    if (!Number.isInteger(correct) || correct < 0) {
      toast("A quantidade deve ser um inteiro não negativo.");
      return;
    }

    const originalQuantity = Math.abs(selectedMovement.quantity);

    if (correct === originalQuantity) {
      toast("A quantidade informada é igual à quantidade original.");
      return;
    }

    if (!Number.isInteger(saldoEsperado) || saldoEsperado < 0) {
      toast("Não foi possível validar o saldo atual do estoque.");
      return;
    }

    try {
      await createCorrection(selectedMovement.id, {
        quantidade_correta: correct,
        justificativa: correctionForm.reason.trim(),
        saldo_esperado: saldoEsperado,
      });

      // O backend é a fonte oficial do saldo e do histórico.
      // Não aplicamos alterações manuais no estado local.
      await refreshInventory();

      setModal(null);
      setSelectedMovement(null);

      setCorrectionForm({
        quantity: "",
        reason: "",
      });

      toast("Correção registrada com sucesso!");
    } catch (error) {
      const message =
        error instanceof Error
          ? error.message
          : "Não foi possível corrigir a movimentação.";

      toast(
        `${message} Se o saldo tiver mudado, consulte novamente a prévia antes de tentar confirmar.`,
      );
    }
  }

  // =========================================================
  // INDICADORES
  // =========================================================

  const activeProducts = products.filter(
    (product) => product.active !== false,
  );

  const low = activeProducts.filter(
    (p) => p.stock > 0 && p.stock <= p.minimum,
  ).length;

  const empty = activeProducts.filter(
    (p) => p.stock === 0,
  ).length;

  const totalUnits = activeProducts.reduce(
    (sum, p) => sum + p.stock,
    0,
  );

  // Valor potencial de venda, calculado com o preço de venda.
  const stockValue = activeProducts.reduce(
    (sum, p) => sum + p.stock * p.price,
    0,
  );

  const filteredProducts = useMemo(
    () =>
      products.filter((p) => {
        const searchable =
          `${p.name} ${p.sku} ${p.category}`.toLowerCase();

        return (
          searchable.includes(globalQuery.trim().toLowerCase()) &&
          searchable.includes(productQuery.trim().toLowerCase()) &&
          (category === "Todas" || p.category === category) &&
          (status === "Todas" || p.status === status)
        );
      }),
    [
      products,
      globalQuery,
      productQuery,
      category,
      status,
    ],
  );

  // =========================================================
  // NAVEGAÇÃO
  // =========================================================

  const navItems: {
    label: Page;
    icon: typeof LayoutDashboard;
  }[] = [
    { label: "Dashboard", icon: LayoutDashboard },
    { label: "Produtos", icon: Package },
    { label: "Estoque", icon: Boxes },
    { label: "Movimentações", icon: ArrowLeftRight },
    { label: "Relatórios", icon: ChartNoAxesCombined },
    { label: "Automação", icon: Zap },
    { label: "Usuários", icon: Users },
    { label: "Configurações", icon: Settings },
  ];

  const go = (p: Page) => {
    setPage(p);
    setMobileMenu(false);
  };

  // =========================================================
  // ESTADO DE AUTENTICAÇÃO: CARREGAMENTO
  // =========================================================

  if (authLoading) {
    return (
      <div className="login-screen">
        <div className="login-card">
          <p className="muted">Validando sessão...</p>
        </div>
      </div>
    );
  }

  // =========================================================
  // ESTADO DE AUTENTICAÇÃO: LOGIN
  // =========================================================

  if (!currentUser) {
    return (
      <Login
        onLogin={handleLogin}
        initialError={authError}
      />
    );
  }

  // =========================================================
  // APLICAÇÃO
  // =========================================================

  return (
    <div className="app-shell">
      <aside
        className={`sidebar ${
          mobileMenu ? "sidebar-open" : ""
        }`}
      >
        <div className="brand">
          <div className="brand-mark">
            <Package size={30} strokeWidth={1.8} />
          </div>

          <div>
            <div className="brand-name">
              Auto<span>Stock</span>
            </div>

            <div className="brand-sub">
              Gestão Inteligente de Estoque
            </div>
          </div>

          <button
            className="icon-btn mobile-close"
            onClick={() => setMobileMenu(false)}
            aria-label="Fechar menu"
          >
            <X size={20} />
          </button>
        </div>

        <nav
          className="nav-list"
          aria-label="Navegação principal"
        >
          {navItems.map(({ label, icon: Icon }) => (
            <button
              key={label}
              className={`nav-item ${
                page === label ? "active" : ""
              }`}
              onClick={() => go(label)}
            >
              <Icon size={20} />
              <span>{label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-version">
            <div className="mini-logo">
              <Package size={23} />
            </div>

            <div>
              <strong>AutoStock v1.0</strong>
              <small>
                Controle • Automação • Resultado
              </small>
            </div>
          </div>

          <div className="demo-label">
            <span className="demo-dot" />
            Ambiente demonstrativo
          </div>
        </div>
      </aside>

      {mobileMenu && (
        <div
          className="backdrop"
          onClick={() => setMobileMenu(false)}
        />
      )}

      <main className="main-area">
        <header className="topbar">
          <button
            className="icon-btn mobile-menu-btn"
            onClick={() => setMobileMenu(true)}
            aria-label="Abrir menu"
          >
            <Menu />
          </button>

          <div className="global-search">
            <Search size={18} />

            <input
              value={globalQuery}
              onChange={(e) => {
                setGlobalQuery(e.target.value);

                if (e.target.value) {
                  setPage("Produtos");
                }
              }}
              placeholder="Buscar produto, SKU ou categoria..."
            />

            <kbd>Ctrl + K</kbd>
          </div>

          <div className="top-actions">
            <button
              className="icon-btn notification"
              onClick={() => go("Automação")}
              aria-label="Notificações"
            >
              <Bell size={20} />
              <i />
            </button>

            <div className="top-divider" />

            <div className="profile">
              <span className="avatar">
                {currentUser.nome
                  .slice(0, 2)
                  .toUpperCase()}
              </span>

              <span className="profile-copy">
                <b>{currentUser.nome}</b>

                <small>
                  {currentUser.papel === "ADMIN"
                    ? "Administrador"
                    : "Operador"}
                </small>
              </span>
            </div>

            <button
              className="icon-btn"
              onClick={handleLogout}
              aria-label="Sair da conta"
              title="Sair"
            >
              <LogOut size={19} />
            </button>
          </div>
        </header>

        <div className="page-content">
          <Suspense
            fallback={
              <div className="panel" role="status">
                Carregando módulo...
              </div>
            }
          >
            {page === "Dashboard" && (
              <Dashboard
                products={products}
                movements={movements}
                onCorrect={openCorrection}
                low={low}
                empty={empty}
                totalUnits={totalUnits}
                stockValue={stockValue}
                period={period}
                setPeriod={setPeriod}
                referenceDate={referenceDate}
                setReferenceDate={setReferenceDate}
                onGo={go}
                onAdd={() => openProductForm()}
                onMovement={() => setModal("movement")}
                onImport={() =>
                  toast(
                    "Importação demonstrativa: selecione um arquivo na área Automação.",
                  )
                }
              />
            )}

            {page === "Produtos" && (
              <ProductsPage
                products={filteredProducts}
                query={productQuery}
                setQuery={setProductQuery}
                clearGlobalQuery={() => setGlobalQuery("")}
                category={category}
                setCategory={setCategory}
                status={status}
                setStatus={setStatus}
                categories={categories}
                loading={productsLoading}
                onAdd={() => openProductForm()}
                onView={viewProduct}
                onEdit={openProductForm}
              />
            )}

            {page === "Estoque" && (
              <StockPage
                products={products}
                onMovement={() => setModal("movement")}
              />
            )}

            {page === "Movimentações" && (
              <MovementsPage
                movements={movements}
                onAdd={() => setModal("movement")}
                onCorrect={openCorrection}
              />
            )}

            {page === "Relatórios" && (
              <ReportsPage
                products={products}
                totalUnits={totalUnits}
                stockValue={stockValue}
              />
            )}

            {page === "Automação" && (
              <AutomationPage onToast={toast} />
            )}

            
            {page === "Usuários" && currentUser.papel === "ADMIN" && (
              <UsersPage
                currentUser={currentUser}
                onToast={toast}
                onCurrentUserUpdated={setCurrentUser}
              />
            )}


            {page === "Configurações" && (
              <SimplePage
                title="Configurações"
                subtitle="Preferências gerais do AutoStock Intelligence."
                icon={<Settings />}
              >
                <div className="settings-row">
                  <div>
                    <b>Notificações de estoque baixo</b>

                    <small>
                      Receber alertas quando um produto atingir o mínimo.
                    </small>
                  </div>

                  <input
                    type="checkbox"
                    defaultChecked
                  />
                </div>

                <div className="settings-row">
                  <div>
                    <b>Resumo diário</b>

                    <small>
                      Exibir resumo operacional no dashboard.
                    </small>
                  </div>

                  <input
                    type="checkbox"
                    defaultChecked
                  />
                </div>

                <div className="settings-row">
                  <div>
                    <b>Fuso horário</b>

                    <small>
                      Horário de Brasília (GMT-3)
                    </small>
                  </div>

                  <span className="muted">
                    America/Recife
                  </span>
                </div>

                <button
                  className="btn btn-primary"
                  onClick={() =>
                    toast(
                      "Preferências salvas nesta demonstração.",
                    )
                  }
                >
                  Salvar preferências
                </button>
              </SimplePage>
            )}
          </Suspense>
        </div>
      </main>

      {/* MODAL DE PRODUTOS */}

      <ProductDialogs
        modal={modal}
        selectedProduct={selectedProduct}
        productForm={productForm}
        setProductForm={setProductForm}
        userRole={currentUser.papel}
        saving={productSaving}
        onClose={() => setModal(null)}
        onEditSelected={openProductForm}
        onSaveProduct={saveProduct}
      />

      {/* MODAL DE MOVIMENTAÇÕES */}

      <MovementDialogs
        modal={modal}
        products={products}
        movementForm={movementForm}
        setMovementForm={setMovementForm}
        correctionForm={correctionForm}
        setCorrectionForm={setCorrectionForm}
        selectedMovement={selectedMovement}
        correctingProduct={correctingProduct}
        onClose={() => setModal(null)}
        onSaveMovement={saveMovement}
        onSaveCorrection={saveCorrection}
      />

      {/* NOTIFICAÇÕES */}

      {notice && (
        <div className="toast">
          <Check size={17} />

          {notice}

          <button
            onClick={() => setNotice("")}
            aria-label="Fechar aviso"
          >
            <X size={15} />
          </button>
        </div>
      )}
    </div>
  );
}

// ===========================================================
// COMPONENTE DE PÁGINA SIMPLES
// ===========================================================

function SimplePage({
  title,
  subtitle,
  icon,
  children,
}: {
  title: string;
  subtitle: string;
  icon: ReactNode;
  children: ReactNode;
}) {
  return (
    <>
      <PageHeader
        eyebrow="ADMINISTRAÇÃO"
        title={title}
        subtitle={subtitle}
      />

      <section className="panel simple-panel">
        <div className="panel-title">
          <span className="gold-icon">
            {icon}
          </span>

          <h3>{title}</h3>
        </div>

        {children}
      </section>
    </>
  );
}

export default App;
