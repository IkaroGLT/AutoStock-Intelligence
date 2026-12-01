
import { useState } from "react";
import { ArrowRight, Package } from "lucide-react";
import { Field } from "../components/common";
import type { LoginRequest } from "../types/api";

type LoginProps = {
  onLogin: (credentials: LoginRequest) => Promise<void>;
  initialError?: string;
};

export function Login({ onLogin, initialError = "" }: LoginProps) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError("");

    if (!email.trim() || !password) {
      setError("Informe seu e-mail e sua senha.");
      return;
    }

    setLoading(true);

    try {
      await onLogin({
        email: email.trim(),
        password,
      });
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Não foi possível realizar o login.",
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="login-screen">
      <div className="login-card">
        <div className="login-brand">
          <div className="brand-mark">
            <Package size={32} />
          </div>
          <div className="brand-name">
            Auto<span>Stock</span>
          </div>
        </div>

        <p className="eyebrow">GESTÃO INTELIGENTE DE ESTOQUE</p>
        <h1>Bem-vindo de volta</h1>
        <p className="muted">Entre na sua conta para continuar.</p>

        <form onSubmit={handleSubmit}>
          <Field label="E-mail">
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="seu@email.com"
              autoComplete="username"
              required
              disabled={loading}
            />
          </Field>

          <Field label="Senha">
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Digite sua senha"
              autoComplete="current-password"
              required
              disabled={loading}
            />
          </Field>

          {(error || initialError) && (
            <p className="error-text" role="alert">
              {error || initialError}
            </p>
          )}

          <button
            type="submit"
            className="btn btn-primary login-submit"
            disabled={loading}
          >
            {loading ? (
              "Autenticando..."
            ) : (
              <>
                Entrar <ArrowRight size={17} />
              </>
            )}
          </button>
        </form>

        <small className="login-demo">
          Acesso protegido • Autenticação via API
        </small>
      </div>
    </div>
  );
}
