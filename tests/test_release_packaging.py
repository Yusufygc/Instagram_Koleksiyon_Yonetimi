"""Yayın paketleme bekçileri: kararlı exe sabitleri, özet kapısı, tek sürüm
kaynağı, kurulum betiği, iş akışları ve tools/release.py."""
import contextlib
import hashlib
import importlib.util
import io
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import build_exe
import build_installer
import build_verify
import version

ROOT = Path(__file__).resolve().parents[1]

# Bu iki dosyanın içeriği exe özetine girer: DEĞİŞTİRME. Bilerek değişiyorsa
# docs/wiki/build-ve-dagitim.md "Exe'yi bilerek değiştirmek" adımları.
LAUNCHER_SHA256 = "8ffabaaaaf9f7b43e2db9999f0d6d6814beae0b334c045d24bb31096f4df63fc"
VERSION_INFO_SHA256 = "75f6321e321176d382d9ae6342abf99649e2840f76fb34518dd18fad30c3abcc"


def read(*parts, encoding="utf-8"):
    return ROOT.joinpath(*parts).read_text(encoding=encoding)


def lf_sha256(*parts):
    data = ROOT.joinpath(*parts).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def release_tool():
    spec = importlib.util.spec_from_file_location("release_tool",
                                                  ROOT / "tools" / "release.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class StableExeTests(unittest.TestCase):
    def test_launcher_and_version_resource_are_pinned(self):
        self.assertEqual(lf_sha256("packaging", "launcher.py"), LAUNCHER_SHA256)
        self.assertEqual(lf_sha256("packaging", "launcher_version_info.txt"),
                         VERSION_INFO_SHA256)
        self.assertIn("filevers=(1, 0, 0, 0)",
                      read("packaging", "launcher_version_info.txt"))

    def test_pyinstaller_arguments_keep_the_exe_stable(self):
        args = build_exe.pyinstaller_arguments(ROOT)
        for required in ("--onedir", "--windowed", "--noupx", "--debug=noarchive",
                         "--clean", "--collect-all=keyring"):
            self.assertIn(required, args)
        self.assertEqual(args[0], str(ROOT / "packaging" / "launcher.py"))
        self.assertTrue(any(a.startswith("--version-file=") for a in args))
        # Uygulamanın kullandığı Qt parçaları paketten çıkarılmaz
        for needed in ("QtMultimedia", "QtNetwork", "QtSvg", "QtWidgets"):
            self.assertNotIn(f"--exclude-module=PySide6.{needed}", args)
            self.assertFalse(build_exe.is_unused(f"PySide6/Qt6{needed[2:]}.dll"))
        self.assertFalse(build_exe.is_unused("PySide6/qml/QtQuick/Dialogs"))
        self.assertEqual(build_exe.LAUNCHER_EPOCH, 1700000000)
        self.assertIn('os.environ["SOURCE_DATE_EPOCH"] = str(LAUNCHER_EPOCH)',
                      read("build_exe.py"))
        data = {a.rsplit(os.pathsep, 1)[-1] for a in args
                if a.startswith("--add-data=")}
        self.assertEqual(data, {"qml", "assets"})

    def test_gate_stops_when_the_exe_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            exe = Path(folder) / "a.exe"
            exe.write_bytes(b"ilk")
            approved = Path(folder) / "launcher.sha256"
            quiet = io.StringIO()
            with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
                with self.assertRaises(SystemExit):
                    build_exe.check_launcher_hash(exe, hash_file=approved)
                build_exe.check_launcher_hash(exe, update=True, hash_file=approved)
                build_exe.check_launcher_hash(exe, hash_file=approved)
                exe.write_bytes(b"degisti")
                with self.assertRaises(SystemExit):
                    build_exe.check_launcher_hash(exe, hash_file=approved)

    def test_approved_hash_file_is_well_formed(self):
        self.assertRegex(read("packaging", "launcher.sha256").strip(),
                         rf"^[0-9a-f]{{64}} \*{version.APP_NAME}\.exe$")

    def test_line_endings_are_fixed_for_every_machine(self):
        self.assertIn("* text=auto eol=lf", read(".gitattributes"))

    def test_build_versions_are_locked(self):
        lock = dict(line.lower().split("==") for line in
                    read("requirements-lock.txt").splitlines() if "==" in line
                    and not line.startswith("#"))
        for name in ("requirements.txt", "requirements-dev.txt",
                     "requirements-build.txt"):
            for line in read(name).splitlines():
                if "==" in line:
                    package, pinned = line.lower().split("==")
                    self.assertEqual(lock.get(package), pinned.strip(), package)
        self.assertIn("shiboken6", lock)


class InstallerTests(unittest.TestCase):
    def test_script_has_the_required_settings(self):
        iss = read("packaging", f"{version.APP_NAME}.iss", encoding="utf-8-sig")
        # Mevcut kurulumla aynı kimlik
        self.assertIn("AppId={{6F1B7C0E-6D9E-4E3E-9C3B-6C4B3B5A9F21}", iss)
        for line in ("PrivilegesRequired=lowest", "CloseApplications=yes",
                     "RestartApplications=no", "Check: RelaunchAfterUpdate",
                     f"OutputBaseFilename={version.APP_NAME}-Setup-{{#AppVersion}}",
                     "SetupIconFile=..\\assets\\app_icon.ico"):
            self.assertIn(line, iss)
        self.assertIn("WizardSilent and not HasParam('/VERYSILENT')", iss)
        # Güncelleme ve deneme başka program kurmaz, masaüstüne yazmaz
        self.assertIn("(CurStep = ssPostInstall) and not WizardSilent", iss)
        self.assertRegex(iss, r'Name: "desktopicon";.*Flags: unchecked')
        self.assertEqual([c for c in iss if ord(c) < 32 and c not in "\n\r\t"], [])

    def test_upgrade_removes_what_the_old_version_left(self):
        iss = read("packaging", f"{version.APP_NAME}.iss", encoding="utf-8-sig")
        section = iss.split("[InstallDelete]")[1].split("\n[")[0]
        entries = [line for line in section.splitlines() if line.startswith("Type:")]
        self.assertEqual(len(entries), 2)
        # Seçilen klasörde bizim exe yoksa içindeki hiçbir şey silinmez
        self.assertIn('Name: "{app}\\_internal"; Check: IsPreviousInstall', entries[0])
        self.assertIn("FileExists(ExpandConstant('{app}\\{#MyAppExeName}'))", iss)
        self.assertIn("\\cache\\qmlcache", entries[1])
        # Kullanıcı verisi silinmez
        for name in ("session.json", "updates.json"):
            self.assertNotIn(name, section)

    def test_qml_disk_cache_is_off(self):
        # Qt önbelleği yalıtım klasörünü tanımaz ve eski sürümün dosyalarını tutar.
        import main  # noqa: F401 - içe aktarınca ortam ayarlanır

        self.assertEqual(os.environ.get("QML_DISABLE_DISK_CACHE"), "1")

    def test_whole_flow_checks_the_installer_it_built(self):
        with tempfile.TemporaryDirectory() as folder:
            installer = Path(folder) / build_installer.installer_path().name

            def compile_installer(command, **kwargs):
                installer.write_bytes(b"kurulum")

            ok = build_verify.CheckResult(True, "tamam")
            with mock.patch.object(build_installer, "find_iscc", return_value="iscc"), \
                    mock.patch.object(build_installer, "INSTALLER_DIR", Path(folder)), \
                    mock.patch.object(build_installer, "installer_path",
                                      return_value=installer), \
                    mock.patch.object(build_installer.build_exe, "executable_path",
                                      return_value=ROOT / "main.py"), \
                    mock.patch("subprocess.run", compile_installer), \
                    mock.patch.object(build_verify, "selftest_check", return_value=ok), \
                    mock.patch.object(build_verify, "launch_check", return_value=ok), \
                    mock.patch.object(build_verify, "installer_check",
                                      return_value=ok) as trial, \
                    mock.patch.dict(os.environ, {"CI": ""}), \
                    mock.patch("sys.stdout", mock.MagicMock()):
                self.assertEqual(build_installer.main(["--skip-build"]), 0)
            self.assertEqual(trial.call_args.args[3], "main.py")
            checksum = installer.with_name(installer.name + ".sha256")
            self.assertTrue(checksum.read_text(encoding="utf-8").endswith(
                f" *{installer.name}\n"))


class VersionAndWorkflowTests(unittest.TestCase):
    def test_single_version_source(self):
        self.assertRegex(version.__version__, r"^\d+\.\d+\.\d+$")
        self.assertEqual(version.RELEASE_REPO,
                         "Yusufygc/Instagram_Koleksiyon_Yonetimi")
        self.assertIn(f"badge/s%C3%BCr%C3%BCm-{version.__version__}-",
                      read("README.md"))

    def test_release_workflow_cannot_skip_the_gate(self):
        workflow = read(".github", "workflows", "release.yml")
        for text in ("python build_installer.py", '"v*"', "--check-tag",
                     "--verify-tag", "contents: write", 'python-version: "3.13.17"',
                     "-c requirements-lock.txt", "python -m pytest",
                     "python -m ruff check"):
            self.assertIn(text, workflow)
        for text in ("--no-verify", "--update-launcher-hash"):
            self.assertNotIn(text, workflow)
        # Etiket adı betiğe gömülmez (komut enjeksiyonu)
        self.assertEqual(workflow.count("${{ github.ref_name }}"), 1)
        self.assertIn("TAG: ${{ github.ref_name }}", workflow)

    def test_ci_runs_lint_tests_and_audit(self):
        workflow = read(".github", "workflows", "ci.yml")
        for text in ("python -m ruff check", "python -m pytest",
                     # Dağıtılan sürümler taranır, yeniden çözülenler değil
                     "python -m pip_audit -r requirements-lock.txt --no-deps"):
            self.assertIn(text, workflow)

    def test_only_commits_on_master_are_released(self):
        workflow = read(".github", "workflows", "release.yml")
        gate = "git merge-base --is-ancestor $env:GITHUB_SHA origin/master"
        self.assertIn(gate, workflow)
        self.assertLess(workflow.index(gate),
                        workflow.index("python build_installer.py"))
        self.assertRegex(workflow,
                         r"choco install innosetup --version=\d+\.\d+\.\d+ ")

    def test_actions_are_pinned_to_full_commits(self):
        for name in ("ci.yml", "release.yml"):
            used = re.findall(r"uses: (\S+)", read(".github", "workflows", name))
            self.assertTrue(used)
            for action in used:
                with self.subTest(workflow=name, action=action):
                    self.assertRegex(action, r"@[0-9a-f]{40}$")

    def test_installer_ships_the_licenses(self):
        iss = read("packaging", f"{version.APP_NAME}.iss", encoding="utf-8-sig")
        for name in ("LICENSE", "THIRD_PARTY_NOTICES.txt",
                     "licenses/lgpl-3.0.txt", "licenses/gpl-3.0.txt"):
            with self.subTest(name=name):
                self.assertTrue((ROOT / name).is_file())
                self.assertIn("..\\" + name.replace("/", "\\"), iss)
        self.assertIn("Tüm hakları saklıdır", read("LICENSE"))
        notices = read("THIRD_PARTY_NOTICES.txt")
        runtime = [line.split("==")[0] for line in
                   read("requirements.txt").splitlines() if "==" in line]
        for package in runtime:
            self.assertIn(package.lower(), notices.lower())


class ReleaseToolTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tool = release_tool()
        self.version_file = Path(temp.name) / "version.py"
        self.version_file.write_text('__version__ = "1.2.3"\n', encoding="utf-8")
        self.readme = Path(temp.name) / "README.md"
        self.readme.write_text("https://img.shields.io/badge/s%C3%BCr%C3%BCm-1.2.3-a\n",
                               encoding="utf-8")

    def test_tag_must_match_the_version(self):
        quiet = io.StringIO()
        with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
            self.assertEqual(self.tool.check_tag("v1.2.3", self.version_file), 0)
            self.assertEqual(self.tool.check_tag("v1.2.4", self.version_file), 1)
            self.assertEqual(self.tool.check_tag("1.2.3", self.version_file), 1)
        with self.assertRaises(SystemExit):
            self.tool.parse_new_version("2.0.0-rc1")

    def run_release(self, new, branch="master", dirty="", tags=""):
        calls = []

        def git(*args):
            calls.append(args)
            return {"rev-parse": branch, "status": dirty,
                    "tag": tags if args[1:2] == ("--list",) else ""}.get(args[0], "")

        with mock.patch.object(self.tool, "git", git), \
                mock.patch.object(self.tool, "VERSION_FILE", self.version_file), \
                mock.patch.object(self.tool, "README", self.readme), \
                mock.patch.object(self.tool, "current_version",
                                  lambda *a: (1, 2, 3)), \
                contextlib.redirect_stdout(io.StringIO()):
            self.tool.main([new])
        return calls

    def test_release_commits_and_tags_but_never_pushes(self):
        calls = self.run_release("1.3.0")
        self.assertIn(("commit", "-m", "chore(release): v1.3.0"), calls)
        self.assertTrue(any(c[:3] == ("tag", "-a", "v1.3.0") for c in calls))
        self.assertFalse(any(c[0] == "push" for c in calls))
        self.assertIn('"1.3.0"', self.version_file.read_text(encoding="utf-8"))
        self.assertIn("BCm-1.3.0-", self.readme.read_text(encoding="utf-8"))

    def test_release_is_refused_in_unsafe_states(self):
        for new, options in (("1.2.3", {}), ("1.3.0", {"branch": "dal"}),
                             ("1.3.0", {"dirty": " M a"}),
                             ("1.3.0", {"tags": "v1.3.0"})):
            with self.subTest(new=new, options=options):
                with self.assertRaises(SystemExit):
                    self.run_release(new, **options)


if __name__ == "__main__":
    unittest.main()
