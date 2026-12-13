import { NextRequest, NextResponse } from "next/server";

const backend = process.env.API_BASE_URL ?? "http://127.0.0.1:8010";
const cookie = "clan-session";
type RouteContext = { params: Promise<{ path: string[] }> };

async function proxy(request: NextRequest, context: RouteContext) {
  const { path } = await context.params;
  const endpoint = path.map(encodeURIComponent).join("/");
  const writing = request.method === "POST";
  if (writing && (!request.headers.get("content-type")?.startsWith("application/json") ||
      request.headers.get("sec-fetch-site") === "cross-site")) {
    return NextResponse.json({ detail: "Invalid request." }, { status: 403 });
  }
  if (writing && endpoint === "auth/logout") {
    const response = NextResponse.json({ ok: true });
    response.cookies.delete(cookie);
    return response;
  }

  const token = request.cookies.get(cookie)?.value;
  const headers = new Headers({ "Content-Type": "application/json" });
  if (token) headers.set("Authorization", "Bearer " + token);

  try {
    const result = await fetch(backend + "/" + endpoint + request.nextUrl.search, {
      method: request.method,
      headers,
      body: writing ? await request.text() : undefined,
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(30000),
    });
    const data = await result.json();
    const login = endpoint === "auth/login" && result.ok;
    const response = NextResponse.json(login ? { ok: true } : data, {
      status: result.status,
      headers: { "Cache-Control": "no-store" },
    });
    if (login) {
      response.cookies.set(cookie, data.access_token, {
        httpOnly: true, sameSite: "lax", secure: request.nextUrl.protocol === "https:", path: "/",
      });
    } else if (result.status === 401) {
      response.cookies.delete(cookie);
    }
    return response;
  } catch {
    return NextResponse.json({ detail: "Cannot connect to the clan API. Check the backend and try again." }, { status: 502 });
  }
}

export { proxy as GET, proxy as POST };
