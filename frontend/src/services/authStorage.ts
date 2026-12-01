
const TOKEN_KEY = "autostock_access_token";

export const authStorage = {
  getToken(): string | null {
    return sessionStorage.getItem(TOKEN_KEY);
  },

  setToken(token: string): void {
    sessionStorage.setItem(TOKEN_KEY, token);
  },

  clearToken(): void {
    sessionStorage.removeItem(TOKEN_KEY);
  },

  hasToken(): boolean {
    return Boolean(this.getToken());
  },
};
