import unittest
from unittest.mock import patch
import desktop_control as pc


class DesktopControlTests(unittest.TestCase):
    def test_rejects_non_web_url(self):
        for value in ("javascript:alert(1)", "file:///C:/Windows/win.ini", "https://"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    pc.open_url(value)

    def test_rejects_credentials_in_url(self):
        with self.assertRaises(ValueError):
            pc.open_url("https://user:password@example.com")

    def test_rejects_unlisted_app(self):
        with self.assertRaises(ValueError):
            pc.launch_app("powershell")

    def test_system_info_is_read_only(self):
        info = pc.system_info()
        self.assertIn("MEXI AI", info)
        self.assertIn("Python:", info)


if __name__ == "__main__":
    unittest.main()
