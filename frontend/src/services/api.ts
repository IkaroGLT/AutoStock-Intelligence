
import { authStorage } from "./authStorage";
import { ApiError } from "./apiErrors";

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

type ApiRequestOptions = RequestInit & {
  auth?: boolean;
};

export async function apiRequest<T>(
  path: string,
  options: ApiRequestOptions = {},
): Promise<T> {
  const { auth = true, headers: customHeaders, ...requestOptions } = options;

  const headers = new Headers(customHeaders);

  const hasBody = requestOptions.body !== undefined &&
    requestOptions.body !== null;

  if (hasBody && !(requestOptions.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  const token = authStorage.getToken();

  if (auth && token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const normalizedPath = path.startsWith("/") ? path : `/${path}`;

  let response: Response;

  try {
    response = await fetch(`${API_BASE_URL}${normalizedPath}`, {
      ...requestOptions,
      headers,
    });
  } catch {
    throw new ApiError(0, "Não foi possível conectar à API.");
  }

  const responseText = await response.text();

  let responseData: unknown = null;

  if (responseText) {
    try {
      responseData = JSON.parse(responseText);
    } catch {
      responseData = responseText;
    }
  }

  if (!response.ok) {
    const detail =
      typeof responseData === "object" &&
      responseData !== null &&
      "detail" in responseData
        ? responseData.detail
        : responseData;

    if (response.status === 401 && token) {
      authStorage.clearToken();

      window.dispatchEvent(
        new CustomEvent("autostock:unauthorized"),
      );
    }

    throw new ApiError(response.status, detail);
  }

  if (response.status === 204 || responseData === null) {
    return undefined as T;
  }

  return responseData as T;
}
