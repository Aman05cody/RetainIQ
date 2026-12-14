import type { MetadataRoute } from "next";

export default function sitemap(): MetadataRoute.Sitemap {
  if (!process.env.SITE_ORIGIN) return [];
  const routes = [
    "/",
    "/platform",
    "/intelligence",
    "/use-cases",
    "/pricing",
    "/resources",
    "/demo",
  ];
  return routes.map((route) => ({ url: new URL(route, process.env.SITE_ORIGIN).href }));
}
