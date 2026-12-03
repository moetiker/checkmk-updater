# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
except that the first subsection is called `New` rather than `Added`. The release
workflow matches on `### New`; renaming it silently drops the section from the
release notes.

This project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### New

### Changed

### Fixed

## 0.3.0 - 2026-12-03

### New

- `--help` lists the options and `--version` prints the version. An unknown argument now stops the script instead of starting a real run.
- Every downloaded package is checked against the SHA256 published on download.checkmk.com. A package with a wrong checksum is deleted and the run stops before any host is touched.
- The manual in `docs/manual.md`, built as the man page `deploy-cmk.8` with `make man`.

### Changed

- The central site host is only updated when every other host succeeded. Otherwise its sites are reported as SKIPPED.
- Packages are installed with `apt-get`, `dnf`/`yum` or `zypper` instead of `dpkg -i` and `rpm -Uvh`, so new dependencies of a Checkmk release are installed too. On Debian and Ubuntu the install waits for a running unattended-upgrades instead of failing on the dpkg lock.
- A site name in `hosts.json` whose version cannot be read stops the run with `Could not read version of site(s)` instead of being skipped silently.

### Fixed

- A failed `omd stop` or `omd update` left the site stopped. The site is now started again and reported as FAILED.
- A site newer than the latest release on download.checkmk.com was downgraded with `omd -f update`. Such a site is now skipped.
- A host whose ssh key login failed hung the run on a password prompt. ssh and scp now run with `BatchMode=yes` and a 10 second connect timeout.

## 0.2.0 - 2026-07-01

### Fixed

- Installed versions such as 2.4.0p33 were no longer recognized after Checkmk renamed the edition keys in stable_downloads.json from cee/cme/cre/cce to pro/ultimatemt/community/ultimate. The new names are mapped to the old ones.

## 0.1.0 - 2026-06-11

### New

- Parallel deployment of Checkmk updates across multiple hosts, each site updated within its own major version and edition.
- Detects the latest release per major version on download.checkmk.com and the OS of each host (Ubuntu, Debian, RHEL/Rocky/Alma, SLES).
- Multiple sites per host; the central site host is always updated last.
- Dry-run mode, per-host log files and a summary report with per-host and per-site timing.
