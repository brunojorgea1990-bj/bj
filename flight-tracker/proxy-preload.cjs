// Preloaded into the google-flights-mcp Node process:
//  1) routes the bundled undici client through HTTPS_PROXY (cloud sandbox);
//  2) asks Google Flights for prices in GFM_CURRENCY (e.g. BRL).
const pkgDir = process.env.GFM_PKG_DIR;
try {
  const undici = require(require.resolve("undici", { paths: [pkgDir || process.cwd()] }));
  if (process.env.HTTPS_PROXY || process.env.https_proxy) undici.setGlobalDispatcher(new undici.EnvHttpProxyAgent());
  const cur = process.env.GFM_CURRENCY;
  if (cur) {
    const orig = undici.request;
    undici.request = (url, opts) => {
      const u = new URL(String(url));
      if (u.hostname === "www.google.com") { u.searchParams.set("curr", cur); u.searchParams.set("gl", "BR"); }
      return orig(u.toString(), opts);
    };
  }
} catch (e) { /* undici not found: run without patches */ }
