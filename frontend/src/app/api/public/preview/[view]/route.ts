import { NextResponse } from "next/server";

import { PlatformApiError } from "@/lib/api/platform";
import { getPreview } from "@/lib/api/public-preview";
import { views } from "@/lib/preview";

const headers = { "Cache-Control": "no-store" };

export async function GET(request: Request, { params }: { params: Promise<{ view: string }> }) {
  const { view } = await params;
  const kind = views.find((value) => value === view);
  if (!kind) return NextResponse.json({ error: "Preview not found." }, { status: 404, headers });
  try {
    const preview = await getPreview(kind, new URL(request.url).searchParams, request.signal);
    return NextResponse.json({ preview }, { headers });
  } catch (error) {
    if (error instanceof RangeError) {
      return NextResponse.json(
        { error: "Check the scenario inputs and try again." },
        { status: 400, headers },
      );
    }
    if (error instanceof PlatformApiError && error.status === 404)
      return NextResponse.json({ preview: null }, { headers });
    if (error instanceof PlatformApiError && error.status === 429) {
      return NextResponse.json(
        { error: "The public demo is busy. Try again shortly." },
        {
          status: 429,
          headers: { ...headers, "Retry-After": error.retryAfter ?? "2" },
        },
      );
    }
    return NextResponse.json(
      { error: "The public benchmark service is temporarily unavailable." },
      { status: 503, headers },
    );
  }
}
