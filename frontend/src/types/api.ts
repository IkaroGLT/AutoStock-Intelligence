
export type UserRole = "ADMIN" | "OPERADOR";

export type ApiUser = {
  id: number;
  nome: string;
  email: string;
  papel: UserRole;
};

export type LoginRequest = {
  email: string;
  password: string;
};

export type LoginResponse = {
  access_token: string;
  token_type: "bearer";
  user: ApiUser;
};

export type PaginatedResponse<T> = {
  items: T[];
  total: number;
  page: number;
  page_size: number;
};

export type ApiValidationError = {
  loc: (string | number)[];
  msg: string;
  type: string;
};
