import unittest
from unittest.mock import patch
import desktop_control as pc


class FakeAutomation:
    FAILSAFE = True
    PAUSE = 0

    @staticmethod
    def size():
        return (1920, 1080)

    @staticmethod
    def click(**kwargs):
        FakeAutomation.last_click = kwargs

    @staticmethod
    def moveTo(*args, **kwargs):
        FakeAutomation.last_move = (args, kwargs)

    @staticmethod
    def scroll(amount):
        FakeAutomation.last_scroll = amount

    @staticmethod
    def hotkey(*keys):
        FakeAutomation.last_hotkey = keys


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

    @patch.object(pc, "_automation", return_value=FakeAutomation)
    def test_mouse_rejects_out_of_bounds(self, _):
        with self.assertRaises(ValueError):
            pc.mouse_click(3000, 100)
        with self.assertRaises(ValueError):
            pc.mouse_move(-1, 100)

    @patch.object(pc, "_automation", return_value=FakeAutomation)
    def test_mouse_click_and_move(self, _):
        pc.mouse_click(100, 200)
        self.assertEqual(FakeAutomation.last_click["x"], 100)
        pc.mouse_move(150, 250)
        self.assertEqual(FakeAutomation.last_move[0], (150, 250))

    @patch.object(pc, "_automation", return_value=FakeAutomation)
    def test_scroll_and_hotkey_bounds(self, _):
        pc.scroll(-5)
        self.assertEqual(FakeAutomation.last_scroll, -5)
        pc.press_hotkey("ctrl", "s")
        self.assertEqual(FakeAutomation.last_hotkey, ("ctrl", "s"))
        with self.assertRaises(ValueError):
            pc.press_hotkey("ctrl", "powershell")
        with self.assertRaises(ValueError):
            pc.scroll(100)


if __name__ == "__main__":
    unittest.main()
