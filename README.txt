ZCodeSync
=========

This portable folder refreshes the model lists for third-party providers in
Z Code. Copy the complete folder to a Windows or Linux computer with Z Code
installed, then run the launcher for that operating system:

  Windows: Refresh Z Code Models.bat
  Linux:   Refresh Z Code Models.sh

On Linux, if needed, make the shell launcher executable with:
  chmod +x "Refresh Z Code Models.sh"

The launcher first looks for Python inside this folder, then checks for a
Python 3 installation on the computer. If Python is missing, Windows tries
to install it for the current user with winget; Linux tries the available
apt, dnf, pacman, or zypper package manager. Package installation may ask for
your administrator password. If automatic setup cannot run, the launcher
opens or prints the official Python download instructions.

You are not a developer if python isn't installed in your pc

The updater uses only Python's standard library. It reads the current
Windows user's or Linux user's Z Code settings and API keys; no settings or
keys are bundled in this folder. It previews model catalog changes and asks
before saving. Providers with disabled status, failed requests, or empty
catalogs keep their saved lists. It backs up settings before changes and
keeps the seven newest updater backups.

Restart Z Code after a successful refresh if it was already open.
