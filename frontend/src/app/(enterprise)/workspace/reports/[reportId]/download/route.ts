import { workspace, uuid } from "@/lib/workspace/scope";
import { PlatformApiError } from "@/lib/api/platform";

export async function GET(
  _request: Request,
  { params }: { params: Promise<{ reportId: string }> },
) {
  const { reportId } = await params;
  if (!uuid.test(reportId)) return new Response("Report unavailable", { status: 404 });
  const { api } = await workspace("workspace");
  try {
    const blob = await api.downloadReport!(reportId);
    const ext = blob.type.includes("csv")
      ? "csv"
      : blob.type === "application/pdf"
        ? "pdf"
        : "json";
    return new Response(blob, {
      headers: {
        "Content-Type": { csv: "text/csv", pdf: "application/pdf", json: "application/json" }[ext],
        "Content-Disposition": `attachment; filename="retainiq-${reportId}.${ext}"`,
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
      },
    });
  } catch (error) {
    return new Response("Report unavailable", {
      status: error instanceof PlatformApiError ? (error.status ?? 503) : 503,
    });
  }
}
