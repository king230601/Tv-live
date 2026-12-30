import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tv_live import Channel, parse_playlist, write_playlist  # noqa: E402


SAMPLE = """#EXTM3U
#EXTINF:-1 tvg-id="news" group-title="新闻",示例新闻台
https://example.com/news.m3u8
#EXTINF:-1 group-title="体育",示例体育台
https://example.com/sports.m3u8
https://example.com/plain.m3u8
"""


class ParsePlaylistTest(unittest.TestCase):
    def test_parses_channels(self):
        channels = parse_playlist(SAMPLE)
        self.assertEqual(len(channels), 3)
        self.assertEqual(channels[0].name, "示例新闻台")
        self.assertEqual(channels[0].group, "新闻")
        self.assertEqual(channels[1].url, "https://example.com/sports.m3u8")

    def test_bare_url_uses_url_as_name(self):
        channels = parse_playlist(SAMPLE)
        self.assertEqual(channels[2].name, "https://example.com/plain.m3u8")

    def test_empty_playlist(self):
        self.assertEqual(parse_playlist("#EXTM3U\n"), [])


class WritePlaylistTest(unittest.TestCase):
    def test_round_trip(self):
        import tempfile

        channels = [Channel(name="台一", url="https://example.com/1.m3u8",
                            info_line='#EXTINF:-1 group-title="组",台一')]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.m3u"
            write_playlist(channels, str(out))
            parsed = parse_playlist(out.read_text(encoding="utf-8"))
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0].name, "台一")


if __name__ == "__main__":
    unittest.main()
