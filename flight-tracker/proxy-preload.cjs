// Route the bundled undici client through HTTPS_PROXY (cloud sandbox only).
const path = require("path");
const pkgDir = process.env.GFM_PKG_DIR;
try {
  const undici = require(require.resolve("undici", { paths: [pkgDir || process.cwd()] }));
  if (process.env.HTTPS_PROXY || process.env.https_proxy) undici.setGlobalDispatcher(new undici.EnvHttpProxyAgent());
} catch (e) { /* no proxy needed / undici missing */ }
