# Checkmk Update Deployment Script

[![CI](https://github.com/moetiker/checkmk-updater/actions/workflows/ci.yml/badge.svg)](https://github.com/moetiker/checkmk-updater/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/moetiker/checkmk-updater)](https://github.com/moetiker/checkmk-updater/releases/latest)

Automated parallel deployment of Checkmk patch updates across a fleet of hosts.

`deploy-cmk.py` is a single-file Python tool for administrators who run several
Checkmk sites spread over multiple servers and want to keep them on the latest
patch level without updating each one by hand. It connects to every host over
SSH, detects the operating system and the current version of each site, looks up
the matching latest patch release on
[download.checkmk.com](https://download.checkmk.com), and rolls the update out to
all hosts in parallel. Each site stays within its own major version and
edition. The central (distributed monitoring) site is always updated last, and a
`--dry-run` mode lets you preview every action before anything is touched.

It has no external dependencies beyond a standard Python 3 install, `wget` and the
`ssh` and `scp` clients on the machine running it. The target hosts need `omd` and
`apt-get` (Debian/Ubuntu), `dnf`/`yum` (RHEL) or `zypper` (SLES). Every host must accept SSH key login without a password prompt, and
the remote user needs passwordless `sudo`.

![Deployment flow](deployment-flow.svg)

## Features

- Auto-detects the latest release per major version from download.checkmk.com
- Detects OS on each host (Ubuntu, Debian, RHEL/CentOS/Rocky, SLES) and downloads the correct package
- Updates each site within its own major version (for example, 2.4.0 sites get 2.4.0 updates, 2.5.0 sites get 2.5.0 updates)
- Supports multiple sites per host
- Deploys to all hosts in parallel, the central site host is always updated last,
  and only if every other host succeeded
- Live output with `[hostname]` prefix during deployment
- Per-host log files with timestamps
- Dry-run mode to preview changes
- Verifies every package against the SHA256 published by Checkmk
- Never downgrades: a site newer than the latest release is skipped
- Restarts a site whose update failed, so it is not left stopped
- Cleans up old packages and unused Checkmk versions
- Summary report at the end showing per-host/site timing and final state

## Setup

1. Create the host file:

```
cp hosts.json.template hosts.json
```

Edit `hosts.json` with your hosts and sites:

```json
{
    "hosts": {
        "cmk-server1": ["site1"],
        "cmk-server2": ["site2a", "site2b"]
    },
    "central": {
        "host": "cmk-central",
        "sites": ["prod"]
    }
}
```

Put every host that runs sites under `hosts`, including standalone hosts that are
not part of the distributed setup. The host under `central` is updated after all
others. Host names are passed to `ssh` as written. Site names must match
`omd sites` on the host; the script aborts if it cannot read a site's version.

2. Create `.pass` file with download credentials:

```
username
password
```

## Usage

Preview what would be updated (`-n` is the short form):

```
./deploy-cmk.py --dry-run
```

Run the deployment:

```
./deploy-cmk.py
```

`--help` lists the options, `--version` prints the version. The full reference,
including exit codes and files, is the manual in [docs/manual.md](docs/manual.md);
`make man` builds it as a man page.

## How it works

1. Fetches available versions from `download.checkmk.com/stable_downloads.json`
2. Connects to all hosts in parallel to detect OS and current site versions,
   and aborts if a host is unreachable or a site's version cannot be read
3. Plans one update per site within its major version and edition; sites that
   are newer than the latest release, or whose version cannot be parsed, are skipped
4. Downloads only the needed packages (per OS and major version), checks their
   SHA256 and removes old packages from the script directory
5. Deploys to all regular hosts in parallel:
   - Copies package via scp
   - Installs package with `apt-get`, `dnf`/`yum` or `zypper`, which also installs
     new dependencies; skipped if `omd versions` already lists the version
   - For each site: stop, update, start; if stop or update fails, starts the site
     again and marks it FAILED
   - Runs `omd cleanup` to remove unused versions, only if every site on the host succeeded
6. Deploys to the central site host last (same steps, but sequential); if any
   other host failed, the central site is not touched and reported as SKIPPED
7. Prints a summary report with per-host duration, per-site timing, version changes, and status (OK/FAILED/SKIPPED)

## Disclaimer

This software is provided "as is", without warranty of any kind (see [LICENSE](LICENSE)).
It stops, updates, and restarts Checkmk sites on production hosts. Review what it does
and always test with `--dry-run` first. Use at your own risk; make sure you have working
backups before running an update.

## Logs

Each run creates a timestamped directory under `logs/` with one log file per host:

```
logs/20260414-153000/cmk-server1.log
logs/20260414-153000/cmk-server2.log
```
