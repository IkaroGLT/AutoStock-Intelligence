
import { apiRequest } from "./api";
import type { ApiUser, UserRole } from "../types/api";

export type ManagedUser = ApiUser & {
  ativo: boolean;
};

export type UserCreatePayload = {
  nome: string;
  email: string;
  password: string;
  papel: UserRole;
};

export type UserProfilePayload = {
  nome: string;
  email: string;
};

export async function listUsers(): Promise<ManagedUser[]> {
  return apiRequest<ManagedUser[]>("/auth/users");
}

export async function createUser(
  payload: UserCreatePayload,
): Promise<ManagedUser> {
  return apiRequest<ManagedUser>("/auth/users", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function updateUserProfile(
  userId: number,
  payload: UserProfilePayload,
): Promise<void> {
  await apiRequest<unknown>(`/auth/users/${userId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function updateUserRole(
  userId: number,
  papel: UserRole,
): Promise<void> {
  await apiRequest<unknown>(`/auth/users/${userId}/role`, {
    method: "PATCH",
    body: JSON.stringify({ papel }),
  });
}

export async function updateUserStatus(
  userId: number,
  ativo: boolean,
): Promise<void> {
  await apiRequest<unknown>(`/auth/users/${userId}/status`, {
    method: "PATCH",
    body: JSON.stringify({ ativo }),
  });
}
