# ZCodeSync

Refresh model lists for third-party providers configured in Z Code.

## Run it

Copy the whole folder to a Windows, Linux, or macOS computer with Z Code installed.

- **Windows:** double-click `windows.bat`.
- **Linux:** run `./linux.sh`. If needed, first run:

  ```sh
  chmod +x linux.sh
  ```
- **macOS:** run `./mac.command` from Terminal. If needed, first run:

  ```sh
  chmod +x mac.command
  ```

The launcher looks for Python 3 bundled in this folder, then checks for an
existing Python installation. If none is available, it tries the platform's
usual installation method. Windows uses `winget`; Linux supports `apt`,
`dnf`, `pacman`, and `zypper`; macOS uses Homebrew when it is installed.
Package installation may ask for your administrator password. If automatic
setup is unavailable, install Python 3 from
[python.org](https://www.python.org/downloads/) and run the launcher again.

If Python is missing, the launcher displays:

> You are not a developer if python isn't installed in your pc

## What it updates

The updater requests each enabled provider's model catalog, shows a preview,
and asks before saving. It adds newly listed model IDs and removes IDs the
provider no longer advertises. Existing model settings and ordering are
preserved where possible.

Providers that are disabled, return an error, or have an empty catalog keep
their saved model lists. The updater backs up the Z Code settings before
writing changes and keeps the seven newest updater backups. Restart Z Code
after a successful refresh if it was already open.

## Privacy

ZCodeSync uses the current operating system user's Z Code settings and provider
API keys locally. The keys and settings are not included in this folder. The
updater uses Python's standard library and requires no third-party Python
packages.
