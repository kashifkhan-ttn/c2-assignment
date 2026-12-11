import { NextResponse } from "next/server";

type AskRequest = {
  apiKey?: unknown;
  question?: unknown;
};

export async function POST(request: Request) {
  let body: AskRequest;
  try {
    const parsed: unknown = await request.json();
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
      return NextResponse.json({ error: "Request body must be an object." }, { status: 400 });
    }
    body = parsed as AskRequest;
  } catch {
    return NextResponse.json({ error: "Request body must be valid JSON." }, { status: 400 });
  }

  if (typeof body.apiKey !== "string" || !body.apiKey.trim()) {
    return NextResponse.json({ error: "An API key is required." }, { status: 401 });
  }
  if (typeof body.question !== "string" || !body.question.trim()) {
    return NextResponse.json({ error: "A question is required." }, { status: 400 });
  }

  const upstreamUrl = process.env.KNOWLEDGE_API_URL ?? "http://127.0.0.1:8000";
  let upstream: Response;
  try {
    upstream = await fetch(`${upstreamUrl.replace(/\/$/, "")}/ask`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-API-Key": body.apiKey,
      },
      body: JSON.stringify({ question: body.question.trim() }),
      cache: "no-store",
    });
  } catch {
    return NextResponse.json(
      { error: "Could not reach the knowledge API. Check that the backend is running." },
      { status: 502 },
    );
  }

  const contentType = upstream.headers.get("content-type") ?? "application/json";
  const responseBody = await upstream.text();
  return new Response(responseBody, {
    status: upstream.status,
    headers: {
      "Content-Type": contentType,
      "Cache-Control": "no-store",
    },
  });
}
