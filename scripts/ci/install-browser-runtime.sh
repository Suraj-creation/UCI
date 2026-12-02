#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../web"

node node_modules/playwright/cli.js install "$@"

launch_browsers() {
  node - "$@" <<'JS'
const playwright = require('playwright');
(async () => {
  for (const name of process.argv.slice(2)) {
    const browser = await playwright[name].launch({ headless: true });
    try {
      const page = await browser.newPage();
      await page.setContent('<title>Runtime check</title>');
      if (await page.title() !== 'Runtime check') throw new Error(name + ' could not render');
    } finally {
      await browser.close();
    }
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
JS
}

# Most hosted runners already have the browser libraries. Only contact the
# distribution mirrors when a real launch shows that additional setup is needed.
if ! launch_browsers "$@"; then
  apt_config=$(mktemp)
  trap 'rm -f "$apt_config"' EXIT
  cat > "$apt_config" <<'APT'
Acquire::http::Timeout "20";
Acquire::https::Timeout "20";
Acquire::Retries "2";
Acquire::Languages "none";
APT
  sudo timeout --kill-after=10s 7m env APT_CONFIG="$apt_config" \
    "$(command -v node)" node_modules/playwright/cli.js install-deps "$@"
  launch_browsers "$@"
fi
