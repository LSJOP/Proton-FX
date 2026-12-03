import unittest

from scripts.compatible_profile import launch_arguments


class CompatibleProfileTests(unittest.TestCase):
    def test_hd2_only_adds_one_argument(self):
        command = ["waitforexitandrun", "/games/Helldivers 2/start_protected_game.exe", "--release"]
        expected = [*command, "--use-d3d11"]
        self.assertEqual(launch_arguments("553850", command), expected)
        self.assertEqual(launch_arguments("553850", expected), expected)
        self.assertEqual(launch_arguments("100", command), command)

    def test_install_script_and_supported_paths(self):
        installer = ["run", "/steam/legacycompat/iscriptevaluator.exe", "script.vdf"]
        self.assertEqual(launch_arguments("553850", installer), installer)
        direct = ["run", r"C:\game\helldivers2.exe", "--release"]
        self.assertEqual(launch_arguments("553850", direct), [*direct, "--use-d3d11"])
