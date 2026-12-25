Z Code Model Refresher
======================

Copy this whole folder to another Windows PC with Z Code installed. Double-click
"Refresh Z Code Models.bat" on a PC that has Z Code installed.

The updater uses that Windows account's own Z Code configuration and API
keys. It does not include or copy your configuration or API keys.

Python 3 is required. The updater uses Python's standard library only and
does not need third-party packages. If Python is missing, the launcher opens
the official Python download page. Install Python, then start the updater
again.

The updater checks enabled providers, previews changes, and asks before
saving. Providers with failed or empty catalogs keep their saved model lists.
Before changes, the updater makes a backup beside the Z Code settings and
keeps the seven newest updater backups.

If Z Code is open when the lists change, restart Z Code to reload them.
