const csrfToken = (): string =>
  document.cookie.match(/(?:^|; )csrftoken=([^;]+)/)?.[1] ?? "";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function api<T = unknown>(
  path: string,
  method = "GET",
  body?: Record<string, unknown>
): Promise<T> {
  const response = await fetch(`/api/${path}`, {
    method,
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken() },
    body: body ? JSON.stringify(body) : undefined,
  });

  const data: unknown =
    response.status === 204 ? null : await response.json().catch(() => null);

  if (!response.ok) {
    const message =
      data && typeof data === "object"
        ? Object.entries(data as Record<string, unknown>)
            .map(([field, value]) => {
              const text = [value].flat().join(" ");
              return field === "detail" ? text : `${field}: ${text}`;
            })
            .join(" ")
        : "Something went wrong. Please try again.";
    throw new ApiError(message, response.status);
  }

  return data as T;
}
