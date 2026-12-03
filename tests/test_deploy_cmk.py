"""Tests for deploy-cmk.py. No ssh, no network: every remote call is stubbed."""
import importlib.util
import pathlib
import types

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "deploy-cmk.py"


@pytest.fixture
def d(tmp_path, monkeypatch):
    """Load deploy-cmk.py fresh (the dash in its name rules out a plain import)."""
    spec = importlib.util.spec_from_file_location("deploy_cmk", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "LOG_DIR", str(tmp_path / "logs"))
    monkeypatch.setattr(mod, "SCRIPT_DIR", str(tmp_path))
    return mod


def test_version_key_order(d):
    vk = d.version_key
    assert vk("2.5.0b1") < vk("2.5.0") < vk("2.5.0p1") < vk("2.5.0p10") < vk("2.6.0b1")
    assert vk("2.4.0p36.cee") == vk("2.4.0p36")
    assert vk("2.5.0p21.ultimatemt") < vk("2.5.0p22")


def test_version_key_rejects_daily_builds(d):
    assert d.version_key("2.4.0-2025.01.01.cee") is None


@pytest.mark.parametrize(("ver", "expected"), [
    ("2.4.0p25.cee", ("2.4.0", "cee")),
    ("2.5.0p21.ultimatemt", ("2.5.0", "cme")),
    ("2.4.0p3.community", ("2.4.0", "cre")),
    ("garbage", (None, None)),
])
def test_parse_version(d, ver, expected):
    assert d.parse_version(ver) == expected


@pytest.mark.parametrize(("distro", "start"), [
    ("noble", "sudo DEBIAN_FRONTEND=noninteractive apt-get install -y"),
    ("el7", "sudo yum install -y"),
    ("el9", "sudo dnf install -y"),
    ("sles15sp5", "sudo zypper --non-interactive --no-gpg-checks install"),
])
def test_install_cmd(d, distro, start):
    cmd = d.install_cmd(distro, "p.pkg")
    assert cmd.startswith(start)
    assert cmd.endswith("/tmp/p.pkg")


def test_verify_pkg(d, tmp_path):
    pkg = tmp_path / "p.deb"
    pkg.write_bytes(b"checkmk")
    good = d.sha256_file(str(pkg))
    assert d.verify_pkg(str(pkg), good)
    assert d.verify_pkg(str(pkg), good.upper())
    assert not d.verify_pkg(str(pkg), "0" * 64)


def test_download_with_bad_checksum_is_removed(d, tmp_path, monkeypatch):
    def fake_wget(cmd, env, check):
        pathlib.Path(cmd[-1]).write_bytes(b"truncated")
        return types.SimpleNamespace(returncode=0)
    monkeypatch.setattr(d.subprocess, "run", fake_wget)
    assert not d.download_pkg("2.4.0p42", "p.deb", "0" * 64, "u", "p")
    assert not (tmp_path / "p.deb").exists()


def test_failed_update_starts_site_again(d, tmp_path, monkeypatch):
    calls = []

    def fake_run(cmd, logger):
        calls.append(cmd[-1])
        return "update" not in cmd[-1]

    monkeypatch.setattr(d, "run", fake_run)
    monkeypatch.setattr(d.subprocess, "run", lambda *a, **k: types.SimpleNamespace(
        returncode=0, stdout="2.4.0p42.cee\n"))
    (tmp_path / "logs").mkdir()
    ok, res = d.deploy("h", ["s"], {"s": ("2.4.0p42.cee", "p.deb")},
                       {"s": "2.4.0p36.cee"}, "noble", str(tmp_path / "logs"))
    assert not ok
    assert res[0][3] == "FAILED"
    assert calls.index("sudo omd start s") > calls.index(
        "sudo omd -f -V 2.4.0p42.cee update --conflict=install s")
    assert "sudo omd cleanup" not in calls


def run_main(d, monkeypatch, versions, fail_hosts=()):
    """Run main() against stubbed hosts h1, h2 and central c; return deploy calls."""
    monkeypatch.setattr(d, "load_config", lambda: ({"h1": ["a"], "h2": ["b"]}, "c", ["m"]))
    monkeypatch.setattr(d, "load_credentials", lambda: ("u", "p"))
    monkeypatch.setattr(d, "get_all_versions", lambda: {
        ("2.4.0", "cee"): ("2.4.0p42", {"noble": ("p.deb", "x")})})
    monkeypatch.setattr(d, "probe_host", lambda h, s: (
        h, "noble", "deb", {x: versions.get(x, "2.4.0p36.cee") for x in s}))
    monkeypatch.setattr(d, "cleanup_old_packages", lambda keep: None)
    monkeypatch.setattr(d, "download_pkg", lambda *a: True)
    called = []

    def fake_deploy(host, sites, vmap, sv, distro, log_dir, dry):
        called.append((host, dict(vmap)))
        ok = host not in fail_hosts
        return ok, [(s, sv[s], None, "OK" if ok else "FAILED", 1) for s in sites]

    monkeypatch.setattr(d, "deploy", fake_deploy)
    code = 0
    try:
        d.main([])
    except SystemExit as exc:
        code = exc.code
    return code, called


def test_central_skipped_when_a_host_failed(d, monkeypatch):
    code, called = run_main(d, monkeypatch, {}, fail_hosts={"h2"})
    assert code == 1
    assert {h for h, _ in called} == {"h1", "h2"}


def test_central_runs_when_all_hosts_succeed(d, monkeypatch):
    code, called = run_main(d, monkeypatch, {})
    assert code in (0, None)
    assert called[-1][0] == "c"


def test_no_downgrade(d, monkeypatch):
    _, called = run_main(d, monkeypatch, {"a": "2.4.0p50.cee"})
    vmaps = dict(called)
    assert "a" not in vmaps["h1"]
    assert vmaps["h2"]["b"][0] == "2.4.0p42.cee"


def test_unreadable_site_aborts_before_deploy(d, monkeypatch):
    code, called = run_main(d, monkeypatch, {"b": None})
    assert code == 1
    assert called == []
