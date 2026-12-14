import { NextResponse } from "next/server";
import { platformClient } from "@/lib/api/platform";

export async function GET(request: Request) {
  try {
    const client = platformClient({ demo: true }, request.signal);
    return NextResponse.json(await client.model(), { headers: { "Cache-Control": "no-store" } });
  } catch {
    return NextResponse.json(
      { error: "The public model metadata is temporarily unavailable." },
      { status: 503 },
    );
  }
}
