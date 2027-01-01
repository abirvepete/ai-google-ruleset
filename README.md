# ai-google-ruleset

Route Google AI, OpenAI and Google Drive independently in **Mihomo** and **sing-box**. Keep Gmail and other Google services on their usual route, with optional rules for desktop apps, Android packages, GitHub, X and Telegram.

[Subscription links](#subscription-paths) · [Configuration examples](#minimal-integration-examples) · [Latest changes](dist/latest_diff.md) · [Build history](https://github.com/abirvepete/ai-google-ruleset/actions/workflows/build.yml)

<details>
<summary>中文说明</summary>

## 如何订阅

这套规则可以让 Gemini、ChatGPT、Google Drive 和 Gmail 分别走不同的出口。已有订阅地址保持不变。首次配置时，按以下步骤操作。

1. 在[订阅表](#subscription-paths)中找到需要的规则，复制对应格式的链接地址。Mihomo 域名组推荐 **MRS**，应用组使用 **YAML** 并设置 `behavior: classical`。sing-box 推荐 **SRS**，也提供可读的 JSON。
2. 展开下方的 [Mihomo](#mihomo-minimal-configuration) 或 [sing-box](#sing-box-minimal-configuration) 示例，合并到已有配置。将 `Google Drive`、`AI`、`OpenAI` 和 `Google` 替换为实际策略组或出站名称，DNS 中的引用也要同步修改。
3. DNS 只使用域名组。按域名优先分流时，先匹配 `google-drive`、`google-ai` 和 `openai`，再匹配 `google-other`，最后用 `google-ai-apps` 和 `openai-apps` 匹配桌面进程或 Android 包名。若希望同一应用始终走同一个出口，可参考[独立中文版的应用优先示例](.README.zh-CN.md#最小接入示例)。

第三方工具与 API 客户端使用独立的 `AI Harness` 组，默认跟随 `OpenAI`。`harness` 匹配 OpenCode、Cursor、OpenRouter 等服务域名，`harness-apps` 匹配 Cherry Studio、Chatbox、RikkaHub 等应用。若要覆盖自定义 API 地址，请把应用规则放在模型域名规则之前。共享浏览器、Node.js、Python 和 VS Code 不按进程整体分流。

可选的 `google-download` 覆盖 Google 更新、视频和静态资源，排在 `google-drive` 之后、`google-ai` 和 `google-other` 之前。`xiaomi-push` 仅含小米推送相关域名。`global-payments` 可独立分流海外支付服务。Google 支付沿用 `google-ai`，Stripe 和 Link 沿用 `openai`。

## 哪些请求会走同一个出口

- `google-ai` 包括 Gemini、AI Studio、Antigravity、NotebookLM 和共享登录域名。Gmail 页面可走 `google-other`，但访问 `accounts.google.com` 登录时仍走 `google-ai`。
- `google-drive` 包括文档编辑、下载和导出。无需单独分流时，可让 Drive 沿用一般 Google 服务的出口。
- `openai` 覆盖 OpenAI 和 ChatGPT。部分 Windows 安装中的 Codex 也使用 `ChatGPT.exe`，可能命中相同的应用规则。
- 可选的 `github` 包含 Copilot 和 npm，`x` 包含媒体域名和短链接。`telegram` 覆盖网站和 CDN，直接连接 IP 的客户端还需单独的 IP 规则。

## 更新与审核

每天 UTC 04:00（北京时间 12:00）检查上游。构建校验通过后，只有内容变化才会提交。[待审域名](dist/auto_discovered_ai.txt)中的关键词命中不会自动加入 AI 分流。查看[来源和命中理由](dist/sources.json)后，可将确认的主机加入[正式清单](rules/google_ai_domains.txt)，将误报加入[忽略清单](rules/ignore_candidates.txt)。普通主机名只匹配自身，`+.` 前缀同时匹配子域。

[变更报告](dist/latest_diff.md)区分覆盖变化与去重。主线通过 Issue 通知更新和构建故障，也支持可选 SMTP 通知。详见[中文维护与故障处理](.README.zh-CN.md#维护与故障处理)。

主线构建成功后，自动保留最近 3 条更新和 7 天内的全部更新。审阅通知在列出的候选全部纳入正式组或明确忽略后才关闭。给通知加标签或留言即可保留。

</details>

## Subscription Paths

Copy a file link from the table into your client. Each link follows the latest published file on `main`.

| Rule set | Coverage | Mihomo | sing-box |
| --- | --- | --- | --- |
| `google-drive` | Drive, Docs, Sheets, Slides, downloads and exports | [MRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/google-drive.mrs) · [YAML](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/google-drive.yaml) · [TXT](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/google-drive.txt) | [SRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/google-drive.srs) · [JSON](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/google-drive.json) |
| `google-ai` | Gemini, AI Studio, Antigravity, NotebookLM and Google sign-in | [MRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/google-ai.mrs) · [YAML](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/google-ai.yaml) · [TXT](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/google-ai.txt) | [SRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/google-ai.srs) · [JSON](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/google-ai.json) |
| `openai` | OpenAI, ChatGPT and related services | [MRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/openai.mrs) · [YAML](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/openai.yaml) · [TXT](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/openai.txt) | [SRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/openai.srs) · [JSON](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/openai.json) |
| `harness` | Third-party AI tools and API gateways | [MRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/harness.mrs) · [YAML](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/harness.yaml) · [TXT](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/harness.txt) | [SRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/harness.srs) · [JSON](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/harness.json) |
| `google-download` | Google downloads, updates, video and static assets | [MRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/google-download.mrs) · [YAML](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/google-download.yaml) · [TXT](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/google-download.txt) | [SRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/google-download.srs) · [JSON](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/google-download.json) |
| `xiaomi-push` | Xiaomi push and resolver hosts | [MRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/xiaomi-push.mrs) · [YAML](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/xiaomi-push.yaml) · [TXT](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/xiaomi-push.txt) | [SRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/xiaomi-push.srs) · [JSON](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/xiaomi-push.json) |
| `global-payments` | International payment gateways and financial services | [MRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/global-payments.mrs) · [YAML](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/global-payments.yaml) · [TXT](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/global-payments.txt) | [SRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/global-payments.srs) · [JSON](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/global-payments.json) |
| `google-other` | General Google services, including Gmail | [MRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/google-other.mrs) · [YAML](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/google-other.yaml) · [TXT](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/google-other.txt) | [SRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/google-other.srs) · [JSON](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/google-other.json) |
| `google-ai-apps` | Google AI desktop processes and Android packages | [YAML](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/google-ai-apps.yaml) | [SRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/google-ai-apps.srs) · [JSON](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/google-ai-apps.json) |
| `openai-apps` | ChatGPT desktop processes and Android packages | [YAML](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/openai-apps.yaml) | [SRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/openai-apps.srs) · [JSON](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/openai-apps.json) |
| `harness-apps` | Dedicated AI clients and coding agents | [YAML](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/harness-apps.yaml) | [SRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/harness-apps.srs) · [JSON](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/harness-apps.json) |
| `github` | GitHub, raw files, release assets, Copilot and npm | [MRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/github.mrs) · [YAML](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/github.yaml) · [TXT](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/github.txt) | [SRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/github.srs) · [JSON](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/github.json) |
| `x` | X, its media CDN and t.co | [MRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/x.mrs) · [YAML](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/x.yaml) · [TXT](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/x.txt) | [SRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/x.srs) · [JSON](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/x.json) |
| `telegram` | Telegram websites and CDN | [MRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/telegram.mrs) · [YAML](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/telegram.yaml) · [TXT](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/telegram.txt) | [SRS](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/telegram.srs) · [JSON](https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/telegram.json) |

- **Mihomo** — Use `behavior: domain` for domain lists. Choose `format: mrs`, `yaml` or `text` to match the file. The two `-apps` lists use `behavior: classical` and `format: yaml`.
- **sing-box** — Use `format: binary` for SRS or `format: source` for JSON. Domain lists work in DNS and routing rules. Use app lists only for routing.

## Ruleset Overview

`AI Harness` follows `OpenAI` by default. To route custom endpoints from dedicated clients such as Cherry Studio and Chatbox through this group, move `harness-apps` above model domains. Shared browsers, VS Code and interpreters rely on domain matching. Android package rules require local app identification.

For a separate download route, place `google-download` after `google-drive` and before `google-ai` and `google-other`. Google payment domains remain in `google-ai`. Stripe and Link remain in `openai`. Use `global-payments` for other payment services and `xiaomi-push` for Xiaomi push hosts.

**Order matters.** The broad suffixes in `google-other` can also match AI and Drive hosts. The examples below match known domains before falling back to process and package names. For example, a link to Gmail opened from ChatGPT follows the Google route.

| Request | First match | Example outbound |
| --- | --- | --- |
| `drive.google.com` | `google-drive` | Google Drive |
| `gemini.google.com` | `google-ai` | AI |
| `accounts.google.com` | `google-ai` | AI |
| `api.openai.com` | `openai` | OpenAI |
| `mail.google.com` | `google-other` | Google |

Google sign-in is shared across services. Even when Gmail, Drive or YouTube traffic uses another outbound, requests to `accounts.google.com` still follow `google-ai`. If you prefer a single Google route, point the Google groups and their DNS traffic at the same outbound.

## Minimal Integration Examples

Merge the relevant sections into your existing configuration. Replace `Google Drive`, `AI`, `OpenAI` and `Google` with your own group or outbound names, including their DNS references. If you omit the Drive group, remove its provider and matching DNS and routing entries together.

### Mihomo Minimal Configuration

<details>
<summary>Show Mihomo providers, DNS policies and routing rules</summary>

```yaml
proxy-groups:
  - name: AI Harness
    type: select
    proxies: [OpenAI, DIRECT]

rule-providers:
  google-drive:
    type: http
    behavior: domain
    format: mrs
    url: "https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/google-drive.mrs"
    path: ./ruleset/google-drive.mrs
    interval: 86400
  google-ai-apps:
    type: http
    behavior: classical
    format: yaml
    url: "https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/google-ai-apps.yaml"
    path: ./ruleset/google-ai-apps.yaml
    interval: 86400
  harness-apps:
    type: http
    behavior: classical
    format: yaml
    url: "https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/harness-apps.yaml"
    path: ./ruleset/harness-apps.yaml
    interval: 86400
  harness:
    type: http
    behavior: domain
    format: mrs
    url: "https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/harness.mrs"
    path: ./ruleset/harness.mrs
    interval: 86400
  openai-apps:
    type: http
    behavior: classical
    format: yaml
    url: "https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/openai-apps.yaml"
    path: ./ruleset/openai-apps.yaml
    interval: 86400
  google-ai:
    type: http
    behavior: domain
    format: mrs
    url: "https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/google-ai.mrs"
    path: ./ruleset/google-ai.mrs
    interval: 86400
  openai:
    type: http
    behavior: domain
    format: mrs
    url: "https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/openai.mrs"
    path: ./ruleset/openai.mrs
    interval: 86400
  google-other:
    type: http
    behavior: domain
    format: mrs
    url: "https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/mihomo/google-other.mrs"
    path: ./ruleset/google-other.mrs
    interval: 86400

dns:
  nameserver-policy:
    "rule-set:google-drive": "https://dns.google/dns-query#Google Drive"
    "rule-set:google-ai": "https://dns.google/dns-query#AI"
    "rule-set:openai": "https://dns.google/dns-query#OpenAI"
    "rule-set:harness": "https://dns.google/dns-query#OpenAI"
    "rule-set:google-other": "https://dns.google/dns-query#Google"

rules:
  - RULE-SET,google-drive,Google Drive
  - RULE-SET,google-ai,AI
  - RULE-SET,openai,OpenAI
  - RULE-SET,harness,AI Harness
  - RULE-SET,google-other,Google
  - RULE-SET,google-ai-apps,AI
  - RULE-SET,openai-apps,OpenAI
  - RULE-SET,harness-apps,AI Harness
```

</details>

### sing-box Minimal Configuration

<details>
<summary>Show sing-box DNS servers, routes and remote rule sets</summary>

```json
{
  "outbounds": [
    {"type": "selector", "tag": "AI Harness", "outbounds": ["OpenAI"], "default": "OpenAI"}
  ],
  "dns": {
    "rules": [
      {
        "rule_set": ["google-drive"],
        "server": "drive-dns"
      },
      {
        "rule_set": ["google-ai"],
        "server": "ai-dns"
      },
      {
        "rule_set": ["openai", "harness"],
        "server": "openai-dns"
      },
      {
        "rule_set": ["google-other"],
        "server": "google-dns"
      }
    ],
    "servers": [
      {
        "type": "https",
        "tag": "drive-dns",
        "server": "8.8.8.8",
        "detour": "Google Drive"
      },
      {
        "type": "https",
        "tag": "ai-dns",
        "server": "8.8.8.8",
        "detour": "AI"
      },
      {
        "type": "https",
        "tag": "openai-dns",
        "server": "8.8.8.8",
        "detour": "OpenAI"
      },
      {
        "type": "https",
        "tag": "google-dns",
        "server": "8.8.8.8",
        "detour": "Google"
      }
    ]
  },
  "route": {
    "rules": [
      {
        "rule_set": "google-drive",
        "outbound": "Google Drive"
      },
      {
        "rule_set": "google-ai",
        "outbound": "AI"
      },
      {
        "rule_set": "harness",
        "outbound": "AI Harness"
      },
      {
        "rule_set": "openai",
        "outbound": "OpenAI"
      },
      {
        "rule_set": "google-other",
        "outbound": "Google"
      },
      {
        "rule_set": "google-ai-apps",
        "outbound": "AI"
      },
      {
        "rule_set": "harness-apps",
        "outbound": "AI Harness"
      },
      {
        "rule_set": "openai-apps",
        "outbound": "OpenAI"
      }
    ],
    "rule_set": [
      {
        "tag": "google-drive",
        "type": "remote",
        "format": "binary",
        "url": "https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/google-drive.srs"
      },
      {
        "tag": "google-ai-apps",
        "type": "remote",
        "format": "binary",
        "url": "https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/google-ai-apps.srs"
      },
      {
        "tag": "harness-apps",
        "type": "remote",
        "format": "binary",
        "url": "https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/harness-apps.srs"
      },
      {
        "tag": "openai-apps",
        "type": "remote",
        "format": "binary",
        "url": "https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/openai-apps.srs"
      },
      {
        "tag": "google-ai",
        "type": "remote",
        "format": "binary",
        "url": "https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/google-ai.srs"
      },
      {
        "tag": "harness",
        "type": "remote",
        "format": "binary",
        "url": "https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/harness.srs"
      },
      {
        "tag": "openai",
        "type": "remote",
        "format": "binary",
        "url": "https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/openai.srs"
      },
      {
        "tag": "google-other",
        "type": "remote",
        "format": "binary",
        "url": "https://raw.githubusercontent.com/abirvepete/ai-google-ruleset/main/dist/singbox/google-other.srs"
      }
    ]
  }
}
```

</details>

## Split Routing Demonstration & Important Notes

- For [app-first routing](.README.zh-CN.md#最小接入示例), move both app rules above the domain rules in the routing list. Keep DNS rules domain-only. On some Windows installations, Codex shares `ChatGPT.exe` with ChatGPT.
- The [Drive list](rules/google_drive_domains.txt) follows [Google Workspace's firewall guidance](https://knowledge.workspace.google.com/admin/drive/drive-and-sites-firewall-and-proxy-settings). It leaves shared login and general cloud storage hosts to their existing policies.
- The Telegram list matches domains. Clients that connect directly to IP addresses need separate IP rules.

## Auto-Update & Email Notifications

[Build Rulesets](https://github.com/abirvepete/ai-google-ruleset/actions/workflows/build.yml) checks for updates daily at **04:00 UTC** and supports manual runs. It fetches six lists from one [MetaCubeX revision](dist/snapshot.json), combines them with [manual rules](rules/), then compiles and verifies both formats. Invalid inputs or large drops in coverage stop publication. Downloads retry up to three times. [Compiler versions and SHA-256 checksums](scripts/sources.py) are pinned.

### Review new AI domains

The generic Google list and the [Google API Discovery directory](https://developers.google.com/discovery/v1/reference/apis/list) supply [candidates](dist/auto_discovered_ai.txt). Keyword matches alone never add an AI route. If the directory is unavailable, the previous directory candidates are retained.

1. Check the source and matched keywords in [sources.json](dist/sources.json). First-seen dates start when tracking begins.
2. Add approved hosts to [google_ai_domains.txt](rules/google_ai_domains.txt). A bare hostname matches only itself. Prefix it with `+.` to include subdomains.
3. Add false positives to [ignore_candidates.txt](rules/ignore_candidates.txt). This affects suggestions only.

### Track changes

The [latest report](dist/latest_diff.md) distinguishes lost coverage from redundant entries removed during deduplication. A candidate-only change can update the index without changing subscriptions. A timestamp alone never triggers a commit.

Actions retains run metrics for 30 days. Changes on `main` generate an issue. Build failures open a separate issue that closes on recovery. To receive email, use GitHub's issue notification settings or configure `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USERNAME`, `MAIL_PASSWORD` and `MAIL_TO` as repository secrets.

After a successful build on `main`, [notification cleanup](.github/workflows/cleanup-notifications.yml) keeps the three newest open update reports and every update from the last seven days. It closes a review report only when all listed candidates have left the queue and are covered by published AI rules or the ignore list. Incomplete reports stay open.

Cleanup only closes matching GitHub Actions reports. Add a label, comment, assignee or milestone to keep a report open. Locked issues, pull requests and build incidents are excluded. To preview with an authenticated GitHub CLI, run `python .github/maintenance/cleanup_notifications.py` from the repository root.
