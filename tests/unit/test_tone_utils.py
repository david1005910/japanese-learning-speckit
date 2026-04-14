"""
피치 악센트 추출 및 다이어그램 유닛 테스트
"""

import pytest
from unittest.mock import patch


# ─── data_parser 피치 악센트 메서드 ──────────────────────────────────────────

class TestGetToneNumbers:
    """get_tone_numbers() — 모라별 1(L)/2(H) 피치 패턴 반환"""

    def test_heiban_word_returns_L_then_H(self):
        """pitch_accent=0 (平板型): L H H H..."""
        from src.core.data_parser import JapaneseDataParser
        parser = JapaneseDataParser()
        # さようなら (pitch_accent=0, 5모라): [1,2,2,2,2]
        tones = parser.get_tone_numbers("さようなら")
        assert tones == [1, 2, 2, 2, 2]

    def test_atamadaka_word_starts_H(self):
        """pitch_accent=1 (頭高型): H L L L..."""
        from src.core.data_parser import JapaneseDataParser
        parser = JapaneseDataParser()
        # ここ (pitch_accent=1 해당 단어)와 동일 — 1모라 heiban 확인
        # 直接 _pitch_pattern 테스트
        from src.core.data_parser import _pitch_pattern
        # 3모라, 頭高型(1): H L L
        assert _pitch_pattern(3, 1) == [2, 1, 1]

    def test_nakadaka_word(self):
        """pitch_accent=k (k≥2): L H...H L..."""
        from src.core.data_parser import _pitch_pattern
        # 4모라, 2형: L H L L
        assert _pitch_pattern(4, 2) == [1, 2, 1, 1]
        # 4모라, 3형: L H H L
        assert _pitch_pattern(4, 3) == [1, 2, 2, 1]

    def test_returns_list_of_ints(self):
        from src.core.data_parser import JapaneseDataParser
        parser = JapaneseDataParser()
        tones = parser.get_tone_numbers("こんにちは")
        assert isinstance(tones, list)
        assert all(isinstance(t, int) for t in tones)
        assert all(t in (1, 2) for t in tones)

    def test_empty_string(self):
        from src.core.data_parser import JapaneseDataParser
        parser = JapaneseDataParser()
        tones = parser.get_tone_numbers("")
        assert tones == []

    def test_single_mora_heiban_is_H(self):
        """1모라 平板型 → [2] (단독 발음 시 고음)"""
        from src.core.data_parser import _pitch_pattern
        assert _pitch_pattern(1, 0) == [2]


class TestGetPinyinWithTones:
    """get_pinyin_with_tones() / get_reading_with_pitch() — 모라별 딕셔너리 리스트"""

    def test_returns_list_of_dicts(self):
        from src.core.data_parser import JapaneseDataParser
        parser = JapaneseDataParser()
        result = parser.get_pinyin_with_tones("こんにちは")
        assert isinstance(result, list)
        assert len(result) > 0
        for item in result:
            assert "syllable" in item
            assert "tone_number" in item
            assert "tone3" in item

    def test_tone_number_is_L_or_H(self):
        from src.core.data_parser import JapaneseDataParser
        parser = JapaneseDataParser()
        result = parser.get_pinyin_with_tones("さようなら")
        for item in result:
            assert item["tone_number"] in (1, 2)

    def test_syllable_is_kana(self):
        from src.core.data_parser import JapaneseDataParser
        parser = JapaneseDataParser()
        result = parser.get_pinyin_with_tones("こんにちは")
        # Each syllable should be hiragana character(s), not empty
        for item in result:
            assert item["syllable"] != ""

    def test_mora_count_matches(self):
        from src.core.data_parser import JapaneseDataParser, _split_morae
        parser = JapaneseDataParser()
        # ありがとう: 5 morae
        result = parser.get_pinyin_with_tones("ありがとう")
        morae = _split_morae("ありがとう")
        assert len(result) == len(morae)

    def test_empty_string(self):
        from src.core.data_parser import JapaneseDataParser
        parser = JapaneseDataParser()
        result = parser.get_pinyin_with_tones("")
        assert result == []


# ─── _split_morae 유닛 테스트 ────────────────────────────────────────────────

class TestSplitMorae:
    def test_plain_hiragana(self):
        from src.core.data_parser import _split_morae
        assert _split_morae("にほんご") == ["に", "ほ", "ん", "ご"]

    def test_youon_combined(self):
        from src.core.data_parser import _split_morae
        # きょう → ['きょ', 'う']
        result = _split_morae("きょう")
        assert result == ["きょ", "う"]

    def test_empty_string(self):
        from src.core.data_parser import _split_morae
        assert _split_morae("") == []


# ─── tone_diagram 모듈 ──────────────────────────────────────────────────────

class TestToneIndicatorHtml:
    def test_returns_html_string(self):
        from src.ui.tone_diagram import tone_indicator_html
        html = tone_indicator_html(1)
        assert isinstance(html, str)
        assert "<span" in html

    def test_low_pitch_label(self):
        from src.ui.tone_diagram import tone_indicator_html
        html = tone_indicator_html(1)
        assert "L" in html

    def test_high_pitch_label(self):
        from src.ui.tone_diagram import tone_indicator_html
        html = tone_indicator_html(2)
        assert "H" in html

    def test_color_applied(self):
        from src.ui.tone_diagram import tone_indicator_html, TONE_COLORS
        for tone in (1, 2):
            color = TONE_COLORS[tone]
            html = tone_indicator_html(tone)
            assert color.lower() in html.lower()


class TestRenderAllTonesChart:
    def test_returns_bytes(self):
        from src.ui.tone_diagram import render_all_tones_chart, HAS_MPL
        result = render_all_tones_chart()
        if HAS_MPL:
            assert isinstance(result, bytes)
            assert len(result) > 0
            # PNG header check
            assert result[:4] == b"\x89PNG"
        else:
            assert result == b""


class TestRenderWordToneDiagram:
    def test_returns_bytes_for_valid_input(self):
        from src.ui.tone_diagram import render_word_tone_diagram, HAS_MPL
        syllables = [
            {"syllable": "に", "tone_number": 1, "tone3": "ni"},
            {"syllable": "ほ", "tone_number": 2, "tone3": "ho"},
            {"syllable": "ん", "tone_number": 2, "tone3": "n"},
            {"syllable": "ご", "tone_number": 2, "tone3": "go"},
        ]
        result = render_word_tone_diagram(syllables)
        if HAS_MPL:
            assert isinstance(result, bytes)
            assert len(result) > 0
            assert result[:4] == b"\x89PNG"
        else:
            assert result == b""

    def test_empty_input(self):
        from src.ui.tone_diagram import render_word_tone_diagram
        result = render_word_tone_diagram([])
        assert result == b""
