import os
import shlex
import stat
import subprocess  # nosec B404 # explicit local argv, no host shell
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import persistence


class StatusPathsTest(unittest.TestCase):
    def test_status_distinguishes_staging_paths_without_creating_them(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name).resolve()
            real_target = root / "target"
            real_target.mkdir()
            (root / "activate_network_adb").touch()

            cases = {
                "present": ("present", root / "present"),
                "missing_tmp": ("missing", root / "missing_tmp"),
                "missing_local": ("missing", root / "missing_local"),
                "file_tmp": ("not a directory", root / "file_tmp"),
                "file_local": ("not a directory", root / "file_local"),
                "symlink_tmp": ("symlink", root / "symlink_tmp"),
                "dangling_tmp": ("symlink", root / "dangling_tmp"),
                "symlink_local": ("symlink", root / "symlink_local"),
            }
            (cases["present"][1] / "local/tmp").mkdir(parents=True)
            (cases["missing_tmp"][1] / "local").mkdir(parents=True)
            cases["missing_local"][1].mkdir()
            (cases["file_tmp"][1] / "local").mkdir(parents=True)
            (cases["file_tmp"][1] / "local/tmp").touch()
            cases["file_local"][1].mkdir()
            (cases["file_local"][1] / "local").touch()
            (cases["symlink_tmp"][1] / "local").mkdir(parents=True)
            (cases["symlink_tmp"][1] / "local/tmp").symlink_to(
                real_target, target_is_directory=True
            )
            (cases["dangling_tmp"][1] / "local").mkdir(parents=True)
            (cases["dangling_tmp"][1] / "local/tmp").symlink_to(
                root / "absent", target_is_directory=True
            )
            cases["symlink_local"][1].mkdir()
            (cases["symlink_local"][1] / "local").symlink_to(real_target, target_is_directory=True)

            for case, (state, data) in cases.items():
                with self.subTest(case=case):
                    script = persistence.STATUS_PATHS_PROBE.replace(
                        "staging_root=/data", "staging_root=" + shlex.quote(str(data))
                    ).replace("quasar_data=/data/quasar", "quasar_data=" + shlex.quote(str(root)))
                    result = subprocess.run(  # nosec B603 B607 # local staging fixture through sh
                        ["sh"], input=script, capture_output=True, text=True, check=True
                    )
                    self.assertEqual(
                        result.stdout.splitlines(),
                        [
                            f"Staging directory {data}/local/tmp: {state}",
                            "activate_adb_quasmodrom missing",
                            "activate_network_adb present",
                        ],
                    )
            self.assertFalse((cases["missing_tmp"][1] / "local/tmp").exists())
            self.assertFalse((cases["missing_local"][1] / "local").exists())


class PrepareStagingTest(unittest.TestCase):
    def run_prepare(self, data_path, expected_uid=None):
        uid = os.getuid() if expected_uid is None else expected_uid
        script = persistence.PREPARE_STAGING.replace(
            "expected_uid=0", f"expected_uid={uid}"
        ).replace("staging_root=/data", "staging_root=" + shlex.quote(str(data_path)))
        return subprocess.run(  # nosec B603 B607 # local staging fixture through sh
            ["sh"], input=script, capture_output=True, text=True, check=False
        )

    def test_creates_missing_staging_directories_and_reuses_existing(self):
        with tempfile.TemporaryDirectory() as name:
            data = Path(name).resolve() / "data"
            data.mkdir()

            first = self.run_prepare(data)
            self.assertEqual(first.returncode, 0, first.stderr)
            created = Path(first.stdout.strip())
            self.assertTrue(created.is_dir())
            self.assertEqual(created.parent, data / "local/tmp")

            second = self.run_prepare(data)
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertTrue(Path(second.stdout.strip()).is_dir())

    def test_rejects_symlinks_non_directories_and_non_root(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name).resolve()
            real_target = root / "target"
            real_target.mkdir()

            cases = {
                "missing_data": root / "missing_data",
                "symlink_data": root / "symlink_data",
                "file_local": root / "file_local",
                "symlink_local": root / "symlink_local",
                "file_tmp": root / "file_tmp",
                "symlink_tmp": root / "symlink_tmp",
                "dangling_tmp": root / "dangling_tmp",
            }
            cases["symlink_data"].symlink_to(real_target, target_is_directory=True)

            cases["file_local"].mkdir()
            (cases["file_local"] / "local").touch()

            cases["symlink_local"].mkdir()
            (cases["symlink_local"] / "local").symlink_to(real_target, target_is_directory=True)

            (cases["file_tmp"] / "local").mkdir(parents=True)
            (cases["file_tmp"] / "local/tmp").touch()

            (cases["symlink_tmp"] / "local").mkdir(parents=True)
            (cases["symlink_tmp"] / "local/tmp").symlink_to(real_target, target_is_directory=True)

            (cases["dangling_tmp"] / "local").mkdir(parents=True)
            (cases["dangling_tmp"] / "local/tmp").symlink_to(
                root / "absent", target_is_directory=True
            )

            for case, data in cases.items():
                with self.subTest(case=case):
                    result = self.run_prepare(data)
                    self.assertNotEqual(result.returncode, 0)
            self.assertEqual(list(real_target.iterdir()), [])

            valid = root / "valid"
            valid.mkdir()
            wrong_uid = self.run_prepare(valid, expected_uid=os.getuid() + 1)
            self.assertNotEqual(wrong_uid.returncode, 0)


class RootMountStatusTest(unittest.TestCase):
    def test_requires_one_unambiguous_root_mount_mode(self):
        for result, expected in (
            (b"ro,relatime\n", "read-only"),
            (b"relatime,rw\n", "read-write"),
            (b"rootcontext=ro,rw\n", "read-write"),
            (b"ro,rw\n", "unknown"),
            (b"ro\nrw\n", "unknown"),
            (b"relatime\n", "unknown"),
            (b"", "unknown"),
        ):
            with (
                self.subTest(result=result),
                patch.object(persistence, "adb_shell", return_value=result),
            ):
                self.assertEqual(persistence.root_mount_status("adb", "station"), expected)
        with patch.object(persistence, "adb_shell", side_effect=ValueError("failed")):
            self.assertEqual(persistence.root_mount_status("adb", "station"), "unknown")

    def test_awk_ignores_shadowed_rootfs_entry_when_real_root_mount_exists(self):
        cases = (
            ("rootfs / rootfs rw 0 0\nubi0:rootfs / ubifs ro,relatime 0 0\n", ["ro,relatime"]),
            ("ubi0:rootfs / ubifs rw,relatime 0 0\n", ["rw,relatime"]),
            ("rootfs / rootfs rw 0 0\n", ["rw"]),
            (
                "ubi0:rootfs / ubifs ro,relatime 0 0\noverlay / overlay rw 0 0\n",
                ["ro,relatime", "rw"],
            ),
        )
        with tempfile.TemporaryDirectory() as name:
            mounts = Path(name) / "mounts"
            for content, expected in cases:
                with self.subTest(content=content):
                    mounts.write_text(content)
                    command = f"{persistence.ROOT_MOUNT_OPTIONS_AWK} {shlex.quote(str(mounts))}"
                    result = subprocess.run(  # nosec B603 B607 # local mounts fixture through sh
                        ["sh", "-c", command], capture_output=True, text=True, check=True
                    )
                    self.assertEqual(result.stdout.splitlines(), expected)


class ApplyScriptTest(unittest.TestCase):
    def run_apply_fixture(
        self,
        mount_script,
        sync_script="exit 0",
        *,
        destination="launch.json",
        replacement=b'{"nodes":[{"tasks":[]}]}\n',
        mounts_content="rootfs / rootfs rw 0 0\nubi0:rootfs / ubifs ro,relatime 0 0\n",
    ):
        backup = (
            persistence.ADB_BACKUP
            if destination == persistence.ADB_SCRIPT
            else persistence.LAUNCH_BACKUP
        )
        with tempfile.TemporaryDirectory() as name:
            root = Path(name).resolve()
            quasar = root / "quasar"
            data = root / "data"
            stage = data / "local/tmp/station-root.abc123"
            payload = stage / "payload"
            bin_dir = root / "bin"
            mounts = root / "mounts"
            quasar.mkdir()
            payload.mkdir(parents=True)
            bin_dir.mkdir()

            files = {
                "version_full": b"0.369.1.46.4778262943.20261013.299\n",
                "activate_adb.sh": b"#!/bin/sh\necho native\n",
                "launch.json": b'{"nodes":[{"tasks":[{"name":"updatesd"}]}]}\n',
            }
            for filename, content in files.items():
                (quasar / filename).write_bytes(content)
                (payload / filename).write_bytes(content)
            (payload / "replacement").write_bytes(replacement)
            mounts.write_text(mounts_content)

            for tool, body in (("mount", mount_script), ("sync", sync_script), ("sleep", "exit 0")):
                tool_path = bin_dir / tool
                tool_path.write_text(f"#!/bin/sh\n{body}\n")
                tool_path.chmod(tool_path.stat().st_mode | stat.S_IXUSR)

            lock = data / "local/tmp/station-root.lock"
            script = (
                persistence.build_apply_script(
                    str(stage), len(files), destination, backup, changed=True, markers=False
                )
                .replace("expected_uid=0", f"expected_uid={os.getuid()}")
                .replace(f"q={persistence.Q}", "q=" + shlex.quote(str(quasar)))
                .replace("staging_root=/data", "staging_root=" + shlex.quote(str(data)))
                .replace(f"lock={persistence.LOCK}", "lock=" + shlex.quote(str(lock)))
                .replace("mounts=/proc/mounts", "mounts=" + shlex.quote(str(mounts)))
                .replace("quasar_data=/data/quasar", "quasar_data=" + shlex.quote(str(data / "q")))
            )
            env = dict(os.environ)
            env["PATH"] = f"{bin_dir}:{env.get('PATH', '')}"
            env["STATE_DIR"] = str(root)
            result = subprocess.run(  # nosec B603 B607 # local synthetic apply fixture through sh
                ["sh"], input=script, capture_output=True, text=True, env=env, check=False
            )
            return {
                "result": result,
                "live": (quasar / destination).read_bytes(),
                "backup_exists": (quasar / backup).exists(),
                "lock_exists": lock.exists(),
                "leftover_temps": list(quasar.glob(".station-root.*")),
                "mount_log": (
                    (root / "mount.log").read_text().splitlines()
                    if (root / "mount.log").exists()
                    else []
                ),
            }

    def test_retries_transient_busy_remount_and_succeeds_cleanly(self):
        mount_script = """printf '%s\\n' "$*" >> "$STATE_DIR/mount.log"
case "$*" in
    *remount,ro*)
        if [ ! -f "$STATE_DIR/ro_tried" ]; then
            touch "$STATE_DIR/ro_tried"
            echo "mount: mounting ubi0:rootfs on / failed: Device or resource busy" >&2
            exit 1
        fi
        ;;
esac
exit 0"""
        outcome = self.run_apply_fixture(mount_script)
        self.assertEqual(outcome["result"].returncode, 0, outcome["result"].stderr)
        self.assertEqual(outcome["result"].stdout, "")
        self.assertEqual(outcome["live"], b'{"nodes":[{"tasks":[]}]}\n')
        self.assertTrue(outcome["backup_exists"])
        self.assertFalse(outcome["lock_exists"])
        self.assertEqual(outcome["leftover_temps"], [])
        self.assertEqual(
            outcome["mount_log"], ["-o remount,rw /", "-o remount,ro /", "-o remount,ro /"]
        )

    def test_emits_busy_warning_after_retries_when_write_and_sync_succeeded(self):
        mount_script = """printf '%s\\n' "$*" >> "$STATE_DIR/mount.log"
case "$*" in
    *remount,ro*)
        echo "mount: mounting ubi0:rootfs on / failed: Device or resource busy" >&2
        exit 1
        ;;
esac
exit 0"""
        outcome = self.run_apply_fixture(mount_script)
        self.assertEqual(outcome["result"].returncode, 0, outcome["result"].stderr)
        self.assertIn(
            persistence.REMOUNT_BUSY_PREFIX
            + "mount: mounting ubi0:rootfs on / failed: Device or resource busy",
            outcome["result"].stdout,
        )
        self.assertEqual(outcome["live"], b'{"nodes":[{"tasks":[]}]}\n')
        self.assertTrue(outcome["backup_exists"])
        self.assertFalse(outcome["lock_exists"])
        self.assertEqual(outcome["leftover_temps"], [])
        self.assertEqual(
            outcome["mount_log"],
            ["-o remount,rw /", "-o remount,ro /", "-o remount,ro /", "-o remount,ro /"],
        )

    def test_fails_loudly_on_non_busy_remount_sync_or_prior_script_failure(self):
        non_busy = self.run_apply_fixture(
            """printf '%s\\n' "$*" >> "$STATE_DIR/mount.log"
case "$*" in *remount,ro*) echo "mount: permission denied" >&2; exit 1 ;; esac"""
        )
        self.assertNotEqual(non_busy["result"].returncode, 0)
        self.assertNotIn(persistence.REMOUNT_BUSY_PREFIX, non_busy["result"].stdout)
        self.assertIn("permission denied", non_busy["result"].stderr)
        self.assertEqual(non_busy["mount_log"], ["-o remount,rw /", "-o remount,ro /"])
        self.assertFalse(non_busy["lock_exists"])

        sync_failed = self.run_apply_fixture("exit 0", sync_script="exit 1")
        self.assertNotEqual(sync_failed["result"].returncode, 0)
        self.assertNotIn(persistence.REMOUNT_BUSY_PREFIX, sync_failed["result"].stdout)
        self.assertFalse(sync_failed["lock_exists"])

        invalid_shell = self.run_apply_fixture(
            """printf '%s\\n' "$*" >> "$STATE_DIR/mount.log"
exit 0""",
            destination="activate_adb.sh",
            replacement=b"#!/bin/sh\nif then\n",
        )
        self.assertNotEqual(invalid_shell["result"].returncode, 0)
        self.assertEqual(invalid_shell["mount_log"], [])
        self.assertFalse(invalid_shell["backup_exists"])
        self.assertFalse(invalid_shell["lock_exists"])

        # Simulate a failure after remount,rw followed by a busy remount,ro in cleanup.
        prior_error = self.run_apply_fixture(
            """case "$*" in
                *remount,rw*) touch "$STATE_DIR/quasar/launch.root_original.json" ;;
                *remount,ro*) echo "mount: Device or resource busy" >&2; exit 1 ;;
            esac"""
        )
        self.assertNotEqual(prior_error["result"].returncode, 0)
        self.assertNotIn(persistence.REMOUNT_BUSY_PREFIX, prior_error["result"].stdout)
        self.assertIn("Device or resource busy", prior_error["result"].stderr)
        self.assertEqual(prior_error["live"], b'{"nodes":[{"tasks":[{"name":"updatesd"}]}]}\n')
        self.assertFalse(prior_error["lock_exists"])

        for bad_mounts in (
            "ubi0:rootfs / ubifs ro,rw 0 0\n",
            "ubi0:rootfs / ubifs rw,relatime,ro 0 0\n",
            "ubi0:rootfs / ubifs relatime 0 0\n",
            "ubi0:rootfs / ubifs ro 0 0\noverlay / overlay rw 0 0\n",
        ):
            with self.subTest(bad_mounts=bad_mounts):
                ambiguous = self.run_apply_fixture(
                    """printf '%s\\n' "$*" >> "$STATE_DIR/mount.log"
exit 0""",
                    mounts_content=bad_mounts,
                )
                self.assertNotEqual(ambiguous["result"].returncode, 0)
                self.assertEqual(ambiguous["mount_log"], [])
                self.assertFalse(ambiguous["lock_exists"])

    def test_apply_change_verifies_readback_before_returning_busy_warning(self):
        files = {
            "version_full": b"0.369.1.46\n",
            "activate_adb.sh": b"#!/bin/sh\n",
            "launch.json": b"old",
        }
        expected_error = "mount: mounting ubi0:rootfs on / failed: Device or resource busy"

        def make_shell(apply_output):
            def fake_shell(_adb, _serial, script):
                if script == persistence.PREPARE_STAGING:
                    return b"/data/local/tmp/station-root.abc123\n"
                if script.startswith("rm -rf "):
                    return b""
                return apply_output

            return fake_shell

        for busy_output in (
            f"{persistence.REMOUNT_BUSY_PREFIX}{expected_error}\n".encode(),
            f"{persistence.REMOUNT_BUSY_PREFIX}\n{expected_error}\n".encode(),
        ):
            with (
                self.subTest(busy_output=busy_output),
                patch.object(persistence, "adb_shell", side_effect=make_shell(busy_output)),
                patch.object(persistence, "adb_run", return_value=b""),
                patch.object(persistence, "adb_read", side_effect=[b"new", b"new"]),
            ):
                warning = persistence.apply_change(
                    "adb",
                    "station",
                    files,
                    "launch.json",
                    b"new",
                    "launch.root_original.json",
                    False,
                )
                self.assertEqual(warning, expected_error)

        with (
            patch.object(
                persistence,
                "adb_shell",
                side_effect=make_shell(
                    f"{persistence.REMOUNT_BUSY_PREFIX}{expected_error}\n".encode()
                ),
            ),
            patch.object(persistence, "adb_run", return_value=b""),
            patch.object(persistence, "adb_read", side_effect=[b"new", b"corrupt"]),
            self.assertRaises(ValueError),
        ):
            persistence.apply_change(
                "adb", "station", files, "launch.json", b"new", "launch.root_original.json", False
            )


class UpdaterStatusTest(unittest.TestCase):
    def test_status_never_turns_a_failed_probe_into_absence(self):
        for result, expected in (
            (b"", "not observed"),
            (b"pid 123\npid 456\n", "running (PID 123, 456)"),
            (b"pid 123\nunknown\n", "unknown"),
            (b"unrecognized\n", "unknown"),
        ):
            with (
                self.subTest(result=result),
                patch.object(persistence, "adb_shell", return_value=result),
            ):
                self.assertEqual(persistence.updater_status("adb", "station"), expected)
        with patch.object(persistence, "adb_shell", side_effect=ValueError("failed")):
            self.assertEqual(persistence.updater_status("adb", "station"), "unknown")

    def test_probe_matches_the_executable_and_complete_argument_list(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name).resolve()
            executable = root / "maind"
            executable.touch()
            other = root / "other"
            other.touch()
            for pid, argv, target in (
                (101, [str(executable), "--updatesd"], executable),
                (102, [str(executable), "--updatesd-extra"], executable),
                (103, [str(executable), "--updatesd", "extra"], executable),
                (104, ["--updatesd", str(executable)], executable),
                (105, [str(executable), "--updatesd"], other),
            ):
                process = root / str(pid)
                process.mkdir()
                (process / "cmdline").write_bytes(b"\0".join(arg.encode() for arg in argv) + b"\0")
                (process / "exe").symlink_to(target)
            script = persistence.UPDATER_PROBE.replace(
                "proc=/proc", "proc=" + shlex.quote(name)
            ).replace(persistence.Q + "/maind", shlex.quote(str(executable)))
            result = subprocess.run(  # nosec B603 B607 # local synthetic proc fixture through sh
                ["sh"], input=script, capture_output=True, text=True, check=True
            )
            self.assertEqual(result.stdout, "pid 101\n")

            (root / "101" / "cmdline").unlink()
            result = subprocess.run(  # nosec B603 B607 # local synthetic proc fixture through sh
                ["sh"], input=script, capture_output=True, text=True, check=True
            )
            self.assertEqual(result.stdout, "unknown\n")


if __name__ == "__main__":
    unittest.main()
