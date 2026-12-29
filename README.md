<div align="center">

# ZCodeSync

**Keep your third-party provider model lists in Z Code fresh — safely.**

*Providers add new models all the time. ZCodeSync fetches each provider's live catalog, shows you exactly what changed, and only writes after you say yes.*

![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue)
![Stdlib only](https://img.shields.io/badge/dependencies-none%20(stdlib%20only)-brightgreen)
![License: MIT](https://img.shields.io/badge/license-MIT-yellow)
![Platforms](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)

</div>

---

## The problem

When you use a third-party provider in [Z Code](https://github.com/zai-org/ZCode), its model list is a snapshot from whenever you configured it. Providers ship new models, rename old ones, and retire others — but your saved list never updates itself. You end up manually editing provider settings, or missing models you already have access to.

This is a known gap: see [zai-org/feedback#659](https://github.com/zai-org/feedback/issues/659), requesting auto-fetch of provider models. Until that's built in, ZCodeSync does it from the outside — carefully.

## What it does

- 🔍 **Reads your existing Z Code provider settings** — no re-entering API keys or base URLs
- 🌐 **Fetches each provider's live model catalog** using the credentials already saved in Z Code
- 🔀 **Compares live vs. saved** and previews the difference before touching anything
- ✋ **Asks before writing** — nothing changes without your explicit confirmation
- 💾 **Backs up first** — keeps the 7 newest backups, so you can always undo
- 🔒 **Private by design** — your API keys never leave your machine except to the provider they belong to
- 📦 **Zero dependencies** — Python 3.8+ standard library only, nothing to `pip install`

## Quick start (30 seconds)

**You need:** Python 3.8 or newer, and Z Code with at least one third-party provider already configured.

Clone or download this repo, then run the launcher for your OS:

| OS | Run |
|---|---|
| Windows | Double-click `windows.bat` |
| macOS | Double-click `mac.command` |
| Linux | `./linux.sh` |

Or run it directly anywhere:

```bash
python zcode_model_refresh.py
```

That's it. The tool finds your settings, checks each provider, shows a preview, and asks before saving.

## What you'll see

A preview of counts per provider before anything is written, for example:

```text
Z Code model catalog check

  Example API: 4 -> 5 (+2, -1)
  Second API: current (3 models)
  Third API: catalog is empty; kept saved list

Save changes for 1 provider(s)? [y/N]
```

Type `y` or `yes` to save **all** proposed changes, press **Enter** to cancel. Close Z Code before refreshing and reopen it after saving. Answer `y` to write the refreshed list (a backup is made first), or anything else to leave your settings untouched.

## How it works

```mermaid
flowchart LR
    A[Find Z Code settings<br/>~/.zcode/v2/provider_config.json] --> B[Read saved providers<br/>base URL + API key]
    B --> C[Fetch live catalog<br/>from each provider]
    C --> D[Compare live vs. saved]
    D --> E{Preview changes<br/>+ ask you}
    E -- No --> F[Exit, nothing written]
    E -- Yes --> G[Backup settings<br/>keep 7 newest]
    G --> H[Write refreshed<br/>model lists]
```

1. **Discover** — locates your Z Code provider settings (see [Settings discovery](#settings-discovery)).
2. **Fetch** — queries each provider's model catalog endpoint with your saved credentials.
3. **Compare** — diffs the live catalog against your saved model list.
4. **Preview & confirm** — shows added/removed counts per provider and waits for your approval.
5. **Backup & write** — saves a timestamped backup, then writes the updated lists.

## Safety guarantees

| Guarantee | How |
|---|---|
| Never writes without asking | Every run previews changes and requires confirmation |
| Always undoable | Timestamped backup before each write; 7 newest kept |
| No credential leakage | Keys are read from your local settings and sent only to their own provider |
| No surprise installs | Python standard library only — audit the single script yourself |
| Redirect-safe | Catalog requests that redirect unexpectedly are blocked rather than followed blindly |

## Provider compatibility

Each provider must use API-key authentication and an HTTPS base URL without embedded credentials, query string, or fragment.

| Z Code API type | Catalog endpoint |
|---|---|
| `openai-chat-completions` | Appends `/models` to the configured base URL |
| `openai-responses` | Appends `/models` to the configured base URL |
| `anthropic-messages` | Appends `/v1/models`, or `/models` if the base URL already ends in `/v1` |

An OpenAI-compatible provider serving `/v1/models` needs a base URL ending in `/v1`. The updater expects a JSON `data` array of objects with string `id` fields, follows `has_more` pagination up to 30 pages, 8 MiB per response. Disabled providers, manual-rule providers, and mismatched saved IDs/rules are skipped; failed/empty/invalid catalogs keep the saved list while other providers still update. New models are enabled and appended in catalog order; retained models keep settings, disabled states, and order; removed models disappear — unless your default model is missing from the catalog, in which case that provider's whole saved list is kept.

## Settings discovery

By default, ZCodeSync looks for your Z Code provider settings at:

```text
~/.zcode/v2/provider_config.json
```

On Windows it also checks `%APPDATA%` and `%LOCALAPPDATA%`, under `ZCode\v2\` and `Z Code\v2\`, using the first match. Run it as the same user who runs Z Code, from any folder — no copying files into the Z Code install directory, no pasting API keys into the updater. Launchers check for portable Python in `python/` or `runtime/`, then an installed interpreter; if Python is missing they may try `winget` / `apt-get` / `dnf` / `pacman` / `zypper` / Homebrew (may need admin approval).

## Backup & undo

Before every write, ZCodeSync saves a backup of your settings and keeps the **7 newest** backups (older ones are pruned). To undo a refresh, copy the `provider_config.before-manual-model-refresh-*.json.bak` backup (UTC timestamp) over `provider_config.json` with Z Code closed, then reopen it. Restoring rolls back the entire file, including API key/provider changes since. Before saving, the updater verifies the new JSON, checks the original hasn't changed mid-refresh, replaces atomically, and stops without writing if the backup fails.

## Privacy

- Your API keys stay on your machine. They are read from your local Z Code settings and used only to authenticate catalog requests **to the provider they belong to**.
- No telemetry, no analytics, no third-party servers.
- The whole tool is one Python file (`zcode_model_refresh.py`) using only the standard library — read it before you run it, that's the point.
- `test_privacy.py` contains tests covering the privacy-sensitive behavior.

## FAQ / Troubleshooting

**"No settings found"**
Z Code isn't installed yet, or no third-party provider has been configured, so `~/.zcode/v2/provider_config.json` doesn't exist. Add a provider in Z Code first, then re-run.

**A provider's catalog comes back empty**
The provider may not expose a model-list endpoint, or it returned an empty/unexpected response. That provider is skipped — your saved list for it is left as-is.

**"Redirect blocked"**
For safety, ZCodeSync refuses to follow unexpected redirects when fetching catalogs (a redirect could send your API key somewhere it shouldn't go). If your provider legitimately redirects its catalog endpoint, check the base URL saved in Z Code and update it to the final URL.

**My default model is missing from the catalog**
ZCodeSync keeps that provider's entire saved list instead of removing your default. Check the provider's catalog/base URL in Z Code.

**Will this break my Z Code setup?**
It only updates provider model lists, only after showing you the diff and getting your confirmation, and only after taking a backup. If anything looks wrong, restore the backup.

## Tests

```bash
py -3 -m unittest -v   # Windows
python3 -m unittest -v  # Linux/macOS
```

Uses temporary settings, dummy keys, simulated responses — checks redirects blocked, restricted permissions (`0600` / protected Windows ACL), backup overwrite protection, failed backup leaves original intact. Never contacts live providers or reads your settings. Note: settings/backups can contain plaintext API keys — never share them in bug reports.

## Limitations

- Only refreshes model lists for providers already configured in Z Code — it doesn't add new providers or manage API keys.
- Depends on providers exposing a compatible catalog endpoint; providers that don't are skipped.
- A workaround, not a replacement for native auto-fetch in Z Code (see [#659](https://github.com/zai-org/feedback/issues/659)).

## License

[MIT](LICENSE) © 2026 MD. Mohiuddin Ahmed

## Contributing

Issues and pull requests welcome — especially reports of providers whose catalogs don't parse, with the (key-free) response shape if you can share it. **Never paste API keys in issues.**

---

<div align="center">

Built by [Slightsmile](https://github.com/Slightsmile) · Not affiliated with Z Code / Z.ai

</div>
