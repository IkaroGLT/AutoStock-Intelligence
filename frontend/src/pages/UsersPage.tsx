
import { useCallback, useEffect, useState } from "react";
import type { FormEvent } from "react";

import {
  AlertCircle,
  Check,
  Pencil,
  Plus,
  RefreshCw,
  Shield,
  ShieldCheck,
  UserRound,
  UserRoundCheck,
  UserRoundX,
} from "lucide-react";

import type { ApiUser, UserRole } from "../types/api";

import {
  createUser,
  listUsers,
  updateUserProfile,
  updateUserRole,
  updateUserStatus,
} from "../services/users";

import type {
  ManagedUser,
  UserCreatePayload,
} from "../services/users";

import {
  Empty,
  Field,
  Modal,
  PageHeader,
} from "../components/common";

type UserModal = "create" | "edit" | "role" | null;

type UserFormState = {
  nome: string;
  email: string;
  password: string;
  papel: UserRole;
};

const initialForm: UserFormState = {
  nome: "",
  email: "",
  password: "",
  papel: "OPERADOR",
};

export function UsersPage({
  currentUser,
  onToast,
  onCurrentUserUpdated,
}: {
  currentUser: ApiUser;
  onToast: (message: string) => void;
  onCurrentUserUpdated: (user: ApiUser) => void;
}) {
  const [users, setUsers] = useState<ManagedUser[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const [modal, setModal] = useState<UserModal>(null);
  const [selectedUser, setSelectedUser] = useState<ManagedUser | null>(null);
  const [form, setForm] = useState<UserFormState>(initialForm);

  

  const loadUsers = useCallback(async () => {
    try {
        const response = await listUsers();
        setUsers(response);
        setError("");
    } catch (err) {
        setError(
        err instanceof Error
            ? err.message
            : "Não foi possível carregar os usuários.",
        );
    } finally {
        setLoading(false);
    }
    }, []);

    useEffect(() => {
    let active = true;

    async function loadInitialUsers() {
        try {
        const response = await listUsers();

        if (active) {
            setUsers(response);
            setError("");
        }
        } catch (err) {
        if (active) {
            setError(
            err instanceof Error
                ? err.message
                : "Não foi possível carregar os usuários.",
            );
        }
        } finally {
        if (active) {
            setLoading(false);
        }
        }
    }

    void loadInitialUsers();

    return () => {
        active = false;
    };
    }, []);



    function closeModal() {
    setModal(null);
    setSelectedUser(null);
    setForm(initialForm);
    }


  function openCreateModal() {
    setSelectedUser(null);
    setForm(initialForm);
    setModal("create");
  }

  function openEditModal(user: ManagedUser) {
    setSelectedUser(user);
    setForm({
      nome: user.nome,
      email: user.email,
      password: "",
      papel: user.papel,
    });
    setModal("edit");
  }

  function openRoleModal(user: ManagedUser) {
    setSelectedUser(user);
    setForm({
      ...initialForm,
      papel: user.papel,
    });
    setModal("role");
  }

  function updateField<K extends keyof UserFormState>(
    field: K,
    value: UserFormState[K],
  ) {
    setForm((current) => ({
      ...current,
      [field]: value,
    }));
  }

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const payload: UserCreatePayload = {
      nome: form.nome.trim(),
      email: form.email.trim(),
      password: form.password,
      papel: form.papel,
    };

    setSaving(true);

    try {
      const createdUser = await createUser(payload);

      setUsers((current) => [...current, createdUser]);
      closeModal();
      onToast("Usuário cadastrado com sucesso.");
    } catch (err) {
      onToast(
        err instanceof Error
          ? err.message
          : "Não foi possível cadastrar o usuário.",
      );
    } finally {
      setSaving(false);
    }
  }

  async function handleEdit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!selectedUser) return;

    const payload = {
      nome: form.nome.trim(),
      email: form.email.trim(),
    };

    setSaving(true);

    try {
      await updateUserProfile(selectedUser.id, payload);

      setUsers((current) =>
        current.map((user) =>
          user.id === selectedUser.id
            ? { ...user, ...payload }
            : user,
        ),
      );

      if (selectedUser.id === currentUser.id) {
        onCurrentUserUpdated({
          ...currentUser,
          ...payload,
        });
      }

      closeModal();
      onToast("Dados do usuário atualizados.");
    } catch (err) {
      onToast(
        err instanceof Error
          ? err.message
          : "Não foi possível atualizar o usuário.",
      );
    } finally {
      setSaving(false);
    }
  }

  async function handleRoleChange(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!selectedUser) return;

    setSaving(true);

    try {
      await updateUserRole(selectedUser.id, form.papel);

      setUsers((current) =>
        current.map((user) =>
          user.id === selectedUser.id
            ? { ...user, papel: form.papel }
            : user,
        ),
      );

      if (selectedUser.id === currentUser.id) {
        onCurrentUserUpdated({
          ...currentUser,
          papel: form.papel,
        });
      }

      closeModal();
      onToast("Papel do usuário atualizado.");
    } catch (err) {
      onToast(
        err instanceof Error
          ? err.message
          : "Não foi possível alterar o papel do usuário.",
      );
    } finally {
      setSaving(false);
    }
  }

  async function handleStatusChange(user: ManagedUser) {
    if (user.id === currentUser.id && user.ativo) {
      onToast("Você não pode desativar sua própria conta.");
      return;
    }

    const action = user.ativo ? "desativar" : "ativar";

    const confirmed = window.confirm(
      `Deseja realmente ${action} o usuário ${user.nome}?`,
    );

    if (!confirmed) return;

    setSaving(true);

    try {
      await updateUserStatus(user.id, !user.ativo);

      setUsers((current) =>
        current.map((item) =>
          item.id === user.id
            ? { ...item, ativo: !user.ativo }
            : item,
        ),
      );

      onToast(
        user.ativo
          ? "Usuário desativado com sucesso."
          : "Usuário ativado com sucesso.",
      );
    } catch (err) {
      onToast(
        err instanceof Error
          ? err.message
          : "Não foi possível alterar o status do usuário.",
      );
    } finally {
      setSaving(false);
    }
  }

  const activeUsers = users.filter((user) => user.ativo).length;
  const inactiveUsers = users.length - activeUsers;
  const administrators = users.filter(
    (user) => user.ativo && user.papel === "ADMIN",
  ).length;

  return (
    <>
      <PageHeader
        eyebrow="ADMINISTRAÇÃO"
        title="Usuários"
        subtitle="Gerencie os acessos e as permissões da plataforma."
        action={
          <button
            className="btn btn-primary"
            onClick={openCreateModal}
            disabled={loading || saving}
          >
            <Plus size={16} />
            Novo usuário
          </button>
        }
      />

      <section className="stats-grid">
        <div className="stat-card">
          <div className="stat-icon">
            <UserRound size={20} />
          </div>
          <div className="stat-content">
            <span>Total de usuários</span>
            <strong>{users.length}</strong>
            <small className="muted">Contas cadastradas</small>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon">
            <UserRoundCheck size={20} />
          </div>
          <div className="stat-content">
            <span>Usuários ativos</span>
            <strong>{activeUsers}</strong>
            <small className="muted">Contas habilitadas</small>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon">
            <UserRoundX size={20} />
          </div>
          <div className="stat-content">
            <span>Usuários inativos</span>
            <strong>{inactiveUsers}</strong>
            <small className="muted">Contas desativadas</small>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon">
            <ShieldCheck size={20} />
          </div>
          <div className="stat-content">
            <span>Administradores</span>
            <strong>{administrators}</strong>
            <small className="muted">Administradores ativos</small>
          </div>
        </div>
      </section>

      <section className="panel table-panel">
        <div className="toolbar">
          <div>
            <h3>Contas cadastradas</h3>
            <p className="muted">
              Usuários e permissões registrados na API.
            </p>
          </div>

          <button
            className="btn btn-outline"
            onClick={() => void loadUsers()}
            disabled={loading || saving}
          >
            <RefreshCw size={15} />
            Atualizar
          </button>
        </div>

        {error && (
          <div className="info-note">
            <AlertCircle size={17} />
            <span>{error}</span>
            <button
              className="btn btn-outline btn-small"
              onClick={() => void loadUsers()}
            >
              Tentar novamente
            </button>
          </div>
        )}

        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Usuário</th>
                <th>E-mail</th>
                <th>Papel</th>
                <th>Status</th>
                <th>Ações</th>
              </tr>
            </thead>

            <tbody>
              {!loading &&
                !error &&
                users.map((user) => (
                  <tr key={user.id}>
                    <td>
                      <div className="product-cell">
                        <span className="product-thumb">
                          <UserRound size={17} />
                        </span>
                        <b>{user.nome}</b>
                        {user.id === currentUser.id && (
                          <span className="status-pill info">
                            Você
                          </span>
                        )}
                      </div>
                    </td>

                    <td className="muted">{user.email}</td>

                    <td>
                      <span className="status-pill info">
                        {user.papel === "ADMIN"
                          ? "Administrador"
                          : "Operador"}
                      </span>
                    </td>

                    <td>
                      <span
                        className={`status-pill ${
                          user.ativo ? "good" : "bad"
                        }`}
                      >
                        {user.ativo ? "Ativo" : "Inativo"}
                      </span>
                    </td>

                    <td>
                      <button
                        className="table-icon"
                        onClick={() => openEditModal(user)}
                        disabled={saving}
                        aria-label={`Editar ${user.nome}`}
                        title="Editar dados"
                      >
                        <Pencil size={16} />
                      </button>

                      <button
                        className="table-icon"
                        onClick={() => openRoleModal(user)}
                        disabled={saving}
                        aria-label={`Alterar papel de ${user.nome}`}
                        title="Alterar papel"
                      >
                        <Shield size={16} />
                      </button>

                      <button
                        className="table-icon"
                        onClick={() => void handleStatusChange(user)}
                        disabled={
                          saving ||
                          (user.id === currentUser.id && user.ativo)
                        }
                        aria-label={
                          user.ativo
                            ? `Desativar ${user.nome}`
                            : `Ativar ${user.nome}`
                        }
                        title={
                          user.ativo
                            ? "Desativar usuário"
                            : "Ativar usuário"
                        }
                      >
                        {user.ativo ? (
                          <UserRoundX size={16} />
                        ) : (
                          <UserRoundCheck size={16} />
                        )}
                      </button>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>

          {loading ? (
            <Empty text="Carregando usuários da API..." />
          ) : !error && users.length === 0 ? (
            <Empty text="Nenhum usuário cadastrado." />
          ) : null}
        </div>

        <div className="table-footer">
          Exibindo <b>{users.length}</b> usuário(s) · Dados da API
        </div>
      </section>

      {modal === "create" && (
        <Modal
          title="Novo usuário"
          subtitle="Cadastre uma nova conta na plataforma."
          onClose={closeModal}
        >
          <form onSubmit={handleCreate} className="form-grid">
            <Field label="Nome completo">
              <input
                required
                maxLength={120}
                value={form.nome}
                onChange={(event) =>
                  updateField("nome", event.target.value)
                }
                placeholder="Nome do usuário"
              />
            </Field>

            <Field label="E-mail">
              <input
                required
                type="email"
                maxLength={255}
                value={form.email}
                onChange={(event) =>
                  updateField("email", event.target.value)
                }
                placeholder="usuario@exemplo.com"
              />
            </Field>

            <Field label="Senha inicial">
              <input
                required
                type="password"
                minLength={8}
                value={form.password}
                onChange={(event) =>
                  updateField("password", event.target.value)
                }
                placeholder="Defina uma senha"
              />
            </Field>

            <Field label="Papel">
              <select
                value={form.papel}
                onChange={(event) =>
                  updateField(
                    "papel",
                    event.target.value as UserRole,
                  )
                }
              >
                <option value="OPERADOR">Operador</option>
                <option value="ADMIN">Administrador</option>
              </select>
            </Field>

            <div className="info-note">
              <ShieldCheck size={17} />
              Administradores possuem acesso à gestão de usuários e às
              funcionalidades administrativas.
            </div>

            <div className="form-actions">
              <button
                type="button"
                className="btn btn-ghost"
                onClick={closeModal}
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
                {saving ? "Salvando..." : "Cadastrar usuário"}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {modal === "edit" && selectedUser && (
        <Modal
          title="Editar usuário"
          subtitle="Atualize os dados cadastrais da conta."
          onClose={closeModal}
        >
          <form onSubmit={handleEdit} className="form-grid">
            <Field label="Nome completo">
              <input
                required
                maxLength={120}
                value={form.nome}
                onChange={(event) =>
                  updateField("nome", event.target.value)
                }
              />
            </Field>

            <Field label="E-mail">
              <input
                required
                type="email"
                maxLength={255}
                value={form.email}
                onChange={(event) =>
                  updateField("email", event.target.value)
                }
              />
            </Field>

            <div className="form-actions">
              <button
                type="button"
                className="btn btn-ghost"
                onClick={closeModal}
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
                {saving ? "Salvando..." : "Salvar alterações"}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {modal === "role" && selectedUser && (
        <Modal
          title="Alterar papel"
          subtitle={`Defina as permissões de ${selectedUser.nome}.`}
          onClose={closeModal}
        >
          <form onSubmit={handleRoleChange} className="form-grid">
            <Field label="Papel do usuário">
              <select
                value={form.papel}
                onChange={(event) =>
                  updateField(
                    "papel",
                    event.target.value as UserRole,
                  )
                }
              >
                <option value="OPERADOR">Operador</option>
                <option value="ADMIN">Administrador</option>
              </select>
            </Field>

            <div className="info-note">
              <ShieldCheck size={17} />
              A alteração será validada pela API conforme as regras de
              permissão e proteção do último administrador ativo.
            </div>

            <div className="form-actions">
              <button
                type="button"
                className="btn btn-ghost"
                onClick={closeModal}
                disabled={saving}
              >
                Cancelar
              </button>

              <button
                type="submit"
                className="btn btn-primary"
                disabled={saving || form.papel === selectedUser.papel}
              >
                <Check size={16} />
                {saving ? "Salvando..." : "Salvar papel"}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
