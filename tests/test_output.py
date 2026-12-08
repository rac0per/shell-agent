import unittest

from shell_agent.output import decode_output


class OutputDecodingTests(unittest.TestCase):
    def test_windows_help_without_a_byte_order_mark(self):
        help_text = "版权所有 (c) Microsoft Corporation。\r\n用法: wsl.exe [Argument]\r\n"
        self.assertEqual(decode_output(help_text.encode("utf-16-le")), help_text)

    def test_utf8_and_bom_marked_output(self):
        text = "中文 output\n"
        for encoding in ("utf-8", "utf-8-sig", "utf-16", "utf-32", "utf-16-be"):
            with self.subTest(encoding=encoding):
                self.assertEqual(decode_output(text.encode(encoding)), text)
        self.assertEqual(decode_output(b"hello\x00world"), "hello\x00world")
        self.assertEqual(decode_output(b"\xffbad UTF-8"), "\ufffdbad UTF-8")
