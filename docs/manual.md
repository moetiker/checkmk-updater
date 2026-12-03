---
title: DEPLOY-CMK
section: 8
header: deploy-cmk manual
footer: deploy-cmk
date: 2026-12-03
---

# NAME

deploy-cmk - update Checkmk sites on several hosts in parallel

# SYNOPSIS

**deploy-cmk.py** [**-n**|**--dry-run**]

**deploy-cmk.py** **--version**

**deploy-cmk.py** **-h**|**--help**

# CONFIGURATION

**deploy-cmk.py** reads two files from its own directory.

`hosts.json` lists the hosts and their sites:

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

`hosts` maps each host name to the sites on it.
Standalone hosts that are not part of a distributed setup go here as well.
`central` names the host of the central site of a distributed setup and its sites.
Host names are passed to **ssh** as written.
Site names must match the output of `omd sites` on the host.

`.pass` holds the download credentials for download.checkmk.com:
the user name on the first line, the password on the second.

# DESCRIPTION

**deploy-cmk.py** updates every site listed in `hosts.json` to the latest release of the site's own major version and edition.
A site on 2.4.0 receives the newest 2.4.0 patch release, a site on 2.5.0 the newest 2.5.0 patch release.

A run has these steps:

1. Fetch the list of current releases and their SHA256 checksums from
   <https://download.checkmk.com/stable_downloads.json>.
2. Connect to every host in parallel, read the distribution from `/etc/os-release` and the version of each site with `omd sites`.
   An unreachable host, an unsupported distribution or a site whose version cannot be read stops the run before anything changes.
3. Plan one update per site.
   A site that is newer than the latest release, or whose version cannot be parsed, is skipped.
4. Download the needed packages into the script directory, verify each against its SHA256 checksum and remove packages that are no longer needed.
5. Update all hosts listed under `hosts` in parallel.
   On each host the package is copied with **scp** and installed with **apt-get**, **dnf**, **yum** or **zypper**, unless `omd versions` already lists the version.
   Each site is then stopped, updated with `omd update` and started.
   When stopping or updating fails, the site is started again and reported as FAILED.
   `omd cleanup` removes unused versions only when every site on the host succeeded.
6. Update the central host with the same steps, after all other hosts.
   When any other host failed, the central host is not touched and its sites are reported as SKIPPED.
7. Print a summary with the duration per host and site, the old and the new version, and the status of each site: OK, FAILED, SKIPPED or DRY-RUN.

All remote commands run through **ssh** with `BatchMode=yes` and `ConnectTimeout=10`.
Every host must accept key login without a password prompt, and the remote user needs **sudo** without a password.

# OPTIONS

- `-n, --dry-run`: Probe the hosts, plan the updates and show the commands that would run. Nothing is downloaded, installed, stopped or updated.
- `--version`: Print the version and exit.
- `-h, --help`: Print a usage summary and exit.

# EXIT STATUS

- `0`: All sites are up to date or were updated.
- `1`: A host could not be probed, a package could not be downloaded or verified, or a site update failed.
- `2`: The command line was not valid.

# FILES

- `hosts.json`: Hosts and sites to update, in the script directory.
- `.pass`: Download credentials, in the script directory.
- `logs/<timestamp>/<host>.log`: One log per host and run, with every command and its output.
- `check-mk-*.deb, check-mk-*.rpm`: Downloaded packages, kept in the script directory until a newer release replaces them.

# EXAMPLES

Show what a run would change:

```sh
./deploy-cmk.py --dry-run
```

Update all sites:

```sh
./deploy-cmk.py
```

# AUTHORS

Manuel Oetiker.

# REPORTING BUGS

<https://github.com/moetiker/checkmk-updater/issues>

# COPYRIGHT

Copyright (c) 2026 Manuel Oetiker.
Released under the MIT licence, see
<https://github.com/moetiker/checkmk-updater/blob/main/LICENSE>.

# SEE ALSO

Project home: <https://github.com/moetiker/checkmk-updater>

**omd**(8), **ssh**(1)

Checkmk documentation: <https://docs.checkmk.com/latest/en/>
