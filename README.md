# Checkmk Update Deployment Script

Automated parallel deployment of Checkmk patch updates across a fleet of hosts.

`deploy-cmk.py` is a single-file Python tool for administrators who run several
Checkmk sites spread over multiple servers and want to keep them on the latest
patch level without updating each one by hand. It connects to every host over
SSH, detects the operating system and the current version of each site, looks up
the matching latest patch release on
[download.checkmk.com](https://download.checkmk.com), and rolls the update out to
all hosts in parallel — each site staying within its own major version and
edition. The central (distributed monitoring) site is always updated last, and a
`--dry-run` mode lets you preview every action before anything is touched.

It has no external dependencies beyond a standard Python 3 install and the `ssh`,
`scp`, `omd`, and `dpkg`/`rpm` commands available on the target hosts.

![Deployment flow](deployment-flow.svg)

## Features

- Auto-detects the latest stable version per major release from download.checkmk.com
- Detects OS on each host (Ubuntu, Debian, RHEL/CentOS/Rocky, SLES) and downloads the correct package
- Updates each site within its own major version (e.g. 2.4.0 sites get 2.4.0 updates, 2.5.0 sites get 2.5.0 updates)
- Supports multiple sites per host
- Deploys to all hosts in parallel, the central site host is always updated last
- Live output with `[hostname]` prefix during deployment
- Per-host log files with timestamps
- Dry-run mode to preview changes
- Cleans up old packages and unused Checkmk versions
- Summary report at the end showing per-host/site timing and final state

## Setup

1. Create credentials file:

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

2. Create `.pass` file with download credentials:

```
username
password
```

## Usage

Preview what would be updated:

```
./deploy-cmk.py --dry-run
```

Run the deployment:

```
./deploy-cmk.py
```

## How it works

1. Fetches available versions from `download.checkmk.com/stable_downloads.json`
2. Connects to all hosts in parallel to detect OS and current site versions
3. Downloads only the needed packages (per OS and major version)
4. Deploys to all regular hosts in parallel:
   - Copies package via scp
   - Installs package (dpkg/rpm)
   - For each site: stop, update, start
   - Runs `omd cleanup` to remove unused versions
5. Deploys to the central site host last (same steps, but sequential)
6. Prints a summary report with per-host duration, per-site timing, version changes, and status (OK/FAILED/SKIPPED)

## Disclaimer

This software is provided "as is", without warranty of any kind (see [LICENSE](LICENSE)).
It stops, updates, and restarts Checkmk sites on production hosts — review what it does
and always test with `--dry-run` first. Use at your own risk; make sure you have working
backups before running an update.

## Logs

Each run creates a timestamped directory under `logs/` with one log file per host:

```
logs/20260414-153000/cmk-server1.log
logs/20260414-153000/cmk-server2.log
```
