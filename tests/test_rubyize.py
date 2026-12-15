"""Contextual fallback regression tests (requires pykakasi)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '考试/艾宾浩斯复习计划'))
from rubyize import annotate

class RubyReadingTests(unittest.TestCase):
    def test_contextual_readings(self):
        examples = {
            '卒業した後は': '<ruby>卒業<rt>そつぎょう</rt></ruby>した<ruby>後<rt>あと</rt></ruby>は',
            '時々': '<ruby>時々<rt>ときどき</rt></ruby>',
            '少々': '<ruby>少々<rt>しょうしょう</rt></ruby>',
            '様々な': '<ruby>様々<rt>さまざま</rt></ruby>な',
            '国々': '<ruby>国々<rt>くにぐに</rt></ruby>',
            '人々': '<ruby>人々<rt>ひとびと</rt></ruby>',
            '悠々': '<ruby>悠々<rt>ゆうゆう</rt></ruby>',
            '片ひざ': '<ruby>片<rt>かた</rt></ruby>ひざ',
            '絶って': '<ruby>絶<rt>た</rt></ruby>って',
            '遮って': '<ruby>遮<rt>さえぎ</rt></ruby>って',
            '鮮やか': '<ruby>鮮<rt>あざ</rt></ruby>やか',
            '各国語訳': '<ruby>各国語<rt>かっこくご</rt></ruby><ruby>訳<rt>やく</rt></ruby>',
            '今年の初め': '<ruby>今年<rt>ことし</rt></ruby>の<ruby>初<rt>はじ</rt></ruby>め',
            '二年生': '<ruby>二年<rt>にねん</rt></ruby><ruby>生<rt>せい</rt></ruby>',
            '着、反対': '<ruby>着<rt>き</rt></ruby>、<ruby>反対<rt>はんたい</rt></ruby>',
            '着ます': '<ruby>着<rt>き</rt></ruby>ます',
            '故郷が': '<ruby>故郷<rt>ふるさと</rt></ruby>が',
            '風があった': '<ruby>風<rt>ふう</rt></ruby>があった',
        }
        for text, expected in examples.items():
            with self.subTest(text=text):
                self.assertEqual(annotate(text), expected)

if __name__ == '__main__':
    unittest.main()
