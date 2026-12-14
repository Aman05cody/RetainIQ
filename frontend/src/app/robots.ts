import type { MetadataRoute } from "next";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: { userAgent: "*", allow: "/", disallow: ["/api/", "/diagnostics", "/sign-in"] },
    ...(process.env.SITE_ORIGIN
      ? { sitemap: new URL("/sitemap.xml", process.env.SITE_ORIGIN).href }
      : {}),
  };
}
