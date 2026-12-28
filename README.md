# ZCodeSync

ZCodeSync refreshes the model lists for third-party providers you already use in Z Code. It compares each provider's live catalog with your saved models and asks before writing changes. It does not install models or add providers.

Run ZCodeSync from any folder. It automatically finds the current user's **Z Code settings**, not the application executable. You don't need to copy files into the Z Code installation directory or paste API keys into the updater.

## Quick start

1. Open Z Code and configure at least one supported provider with an API key and an HTTPS base URL. Close Z Code before refreshing to avoid competing writes.
2. Download or clone this repository. Keep the launcher and [zcode_model_refresh.py](zcode_model_refresh.py) together. Run the launcher as the same user who runs Z Code.

   | Platform | Run from the project folder |
   | --- | --- |
   | Windows | Double-click `windows.bat` |
   | Linux | `sh linux.sh` |
   | macOS | `sh mac.command` in Terminal |

3. Review the counts for each provider. Type `y` or `yes` to save **all** proposed changes, or press **Enter** to cancel. Reopen Z Code after saving.

The updater needs Python 3.8 or newer and uses only the standard library. If you already have Python, you can skip the launcher and run `py -3 zcode_model_refresh.py` on Windows or `python3 zcode_model_refresh.py` on Linux and macOS.

The launchers check for a portable Python runtime in `python/` or `runtime/`, then look for an installed interpreter. If Python is missing, they may try to install it using `winget` on Windows, `apt-get`, `dnf`, `pacman`, or `zypper` on Linux, or Homebrew on macOS. Installation may require administrator approval. If setup fails, [install Python](https://www.python.org/downloads/) and try again.

## Reading the preview

```text
Z Code model catalog check

  Example API: 4 -> 5 (+2, -1)
  Second API: current (3 models)
  Third API: catalog is empty; kept saved list

Save changes for 1 provider(s)? [y/N]
```

Here, Example API would gain two models and lose one. The preview shows **counts, not model IDs**. If there are no verified changes, the updater exits without asking you to save. Check each provider's status: a skipped provider is not necessarily up to date.

- **New models** are enabled and appended in catalog order. Duplicate catalog IDs are counted once.
- **Retained models** keep their settings, including disabled states, and their relative order. The updater also preserves custom ordering where available.
- **Removed models** disappear from the saved list when the provider no longer advertises them. If the catalog omits your default model, the updater keeps that provider's entire saved list instead.

## Provider compatibility

The updater reads the API type from Z Code. Each provider must use API-key authentication and an HTTPS base URL without embedded credentials, a query string, or a fragment.

| Z Code API type | Catalog endpoint |
| --- | --- |
| `openai-chat-completions` | Appends `/models` to the configured base URL |
| `openai-responses` | Appends `/models` to the configured base URL |
| `anthropic-messages` | Appends `/v1/models`, or `/models` if the base URL already ends in `/v1` |

For example, an OpenAI-compatible provider that serves `/v1/models` needs a base URL ending in `/v1`. The updater expects a JSON `data` array of objects with string `id` fields. It follows `has_more` cursor pagination for up to 30 pages, with an 8 MiB limit per response.

The updater skips disabled providers, providers with manual model rules, and providers whose saved model IDs and rules do not match. It keeps the saved list if a request fails, the catalog is empty or invalid, or it detects unsupported pagination. Other eligible providers can still be updated.

## How ZCodeSync finds your settings

ZCodeSync looks for `~/.zcode/v2/provider_config.json` in your home directory first. On Windows, it also checks `%APPDATA%` and then `%LOCALAPPDATA%`, looking under `ZCode\v2\` and `Z Code\v2\` in each. It uses the first matching file.

If no settings file is found, open Z Code, save a provider, and run the updater under the same OS account. A configuration stored outside these locations is not detected automatically.

## Backups and recovery

Before saving, the updater verifies the new JSON, checks that the original file has not changed during the refresh, and creates a timestamped backup beside it. It replaces the settings file atomically and keeps the seven newest updater backups.

If the updater cannot create the backup, it stops without replacing your settings. After a successful save, it prints the backup path.

**To undo a refresh:**

1. Close Z Code and make a private copy of the current `provider_config.json`.
2. Find the `provider_config.before-manual-model-refresh-*.json.bak` file for the refresh you want to undo. The timestamp in the filename is in UTC.
3. Copy that backup over `provider_config.json`, then reopen Z Code.

Restoring a backup rolls back the **entire file**, including any API key or provider changes made since that backup.

## Privacy and API keys

- ZCodeSync reads API keys from your local settings and sends each key to its configured provider over HTTPS to fetch the model catalog. Only configure providers you trust.
- The updater does not follow redirects. If you see `redirect blocked`, check the provider's official catalog endpoint and update the base URL in Z Code. The saved list stays unchanged.
- New backups and replacement settings files are created with current-user-only permissions (a protected Windows ACL or mode `0600` on Linux and macOS). This does not change permissions on older backups or encrypt their contents.
- Settings and backups can contain plaintext API keys. The repository's `.gitignore` excludes common settings, backup, and secret files, but it does not protect files already tracked by Git. Do not share these files in bug reports.

## Running the privacy tests

From the project folder, run `py -3 -m unittest -v` on Windows or `python3 -m unittest -v` on Linux and macOS.

[The tests](test_privacy.py) use temporary settings, dummy keys, and simulated provider responses. They check that redirects are blocked, new files have restricted permissions, existing files cannot be overwritten during backup creation, and a failed backup leaves the original settings intact. They do not contact live providers or read your Z Code settings.
