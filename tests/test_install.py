"""Checks the installer's ini editing and single-line guard, which take values a user types or pastes."""
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = open(os.path.join(ROOT, "install.sh")).read()
INI_SET = re.search(r"^INI_SET='(.*?)^'$", SCRIPT, re.S | re.M).group(1)
ONELINE = re.search(r"^oneline\(\) .*$", SCRIPT, re.M).group(0)


def ini_set(text, pairs):
    with tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False) as f:
        f.write(text)
    try:
        data = "".join(f"{k}\n{v}\n" for k, v in pairs)
        subprocess.run([sys.executable, "-c", INI_SET, f.name], input=data, text=True, check=True)
        return open(f.name).read()
    finally:
        os.unlink(f.name)


class IniSet(unittest.TestCase):
    def test_special_characters_are_literal(self):
        key = r"a|b&c\1\\d$HOME`x`;'\""
        out = ini_set("[agent]\napi_key = old\nsource = birdnet-pi\n", [("api_key", key)])
        self.assertEqual(out, f"[agent]\napi_key = {key}\nsource = birdnet-pi\n")

    def test_missing_key_is_added_and_others_kept(self):
        out = ini_set("[agent]\napi_key = k\n", [("device_id", "d|1"), ("station_id", "s&2")])
        self.assertEqual(out, "[agent]\napi_key = k\ndevice_id = d|1\nstation_id = s&2\n")

    def test_endpoint_migrates_only_from_old_address(self):
        new = "https://wlnw.org/api/v1/events"
        old = ini_set("endpoint = https://wildnetwork.arunrajiah.com/api/v1/events\n", [("endpoint_migrate", new)])
        self.assertEqual(old, f"endpoint = {new}\n")
        own = ini_set("endpoint = http://my.server/api\n", [("endpoint_migrate", new)])
        self.assertEqual(own, "endpoint = http://my.server/api\n")

    def test_key_names_are_not_patterns(self):
        out = ini_set("api.key = x\napi_key = y\n", [("api_key", "z")])
        self.assertEqual(out, "api.key = x\napi_key = z\n")


class OneLine(unittest.TestCase):
    def run_check(self, value):
        return subprocess.run(["bash", "-c", ONELINE + '\noneline key "$1"; echo ok', "_", value],
                              capture_output=True, text=True)

    def test_plain_value_passes(self):
        self.assertEqual(self.run_check("abc|&\\").stdout, "ok\n")

    def test_newline_and_carriage_return_are_refused(self):
        for v in ("abc\napi_key = evil", "abc\r"):
            r = self.run_check(v)
            self.assertEqual(r.returncode, 1)
            self.assertIn("single line", r.stdout)


if __name__ == "__main__":
    unittest.main()
