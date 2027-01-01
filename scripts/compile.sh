#!/usr/bin/env bash
set -euo pipefail

domains=(google-ai openai google-other google-drive github x telegram harness google-download xiaomi-push global-payments)
for name in "${domains[@]}"; do
  .build/mihomo convert-ruleset domain text "dist/mihomo/$name.txt" "dist/mihomo/$name.mrs"
done
for name in "${domains[@]}" google-ai-apps openai-apps harness-apps; do
  .build/sing-box rule-set compile "dist/singbox/$name.json" -o "dist/singbox/$name.srs"
done
