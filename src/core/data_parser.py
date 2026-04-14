"""
데이터 파싱 모듈
일본어 어휘 파싱 및 히라가나/로마자 변환
"""

import re
from typing import List, Dict, Optional


def _split_morae(reading: str) -> List[str]:
    """
    히라가나/카타카나 문자열을 모라(mora) 단위로 분리.
    예) 'にほんご' → ['に', 'ほ', 'ん', 'ご']
        'きょう' → ['きょ', 'う']
    """
    small_kana = set('ぁぃぅぇぉゃゅょっァィゥェォャュョッ')
    combining_small = set('ぁぃぅぇぉゃゅょァィゥェォャュョ')  # only combining (not っ/ッ)
    morae: List[str] = []
    i = 0
    while i < len(reading):
        char = reading[i]
        # Long vowel mark or combining small kana: attach to previous mora
        if i + 1 < len(reading) and reading[i + 1] in combining_small:
            morae.append(char + reading[i + 1])
            i += 2
        else:
            morae.append(char)
            i += 1
    return morae


def _pitch_pattern(n_morae: int, pitch_type: int) -> List[int]:
    """
    모라 수와 피치 타입으로 H(2)/L(1) 패턴 생성.

    pitch_type 0 (平板型 heiban):   L H H H ...
    pitch_type 1 (頭高型 atamadaka): H L L L ...
    pitch_type k (k≥2):            L H H(k-1 개) L L ...

    Returns:
        List[int] with values 1 (L) or 2 (H)
    """
    if n_morae == 0:
        return []
    if pitch_type == 0:
        if n_morae == 1:
            return [2]
        return [1] + [2] * (n_morae - 1)
    elif pitch_type == 1:
        return [2] + [1] * (n_morae - 1)
    else:
        result = [1]  # mora 1 → L
        h_count = min(pitch_type - 1, n_morae - 1)
        result += [2] * h_count
        result += [1] * max(0, n_morae - 1 - h_count)
        return result


class JapaneseDataParser:
    """일본어 데이터 파서"""

    def __init__(self):
        self.vocabulary: List[Dict] = []

    # ── 어휘 로딩 ─────────────────────────────────────────────────────────────

    def load_jlpt_words(self, level: str = "N5") -> List[Dict]:
        """
        JLPT 레벨별 단어 로드 (data/vocabulary.json 에서)

        Args:
            level: JLPT 레벨 ('N5', 'N4', 'N3', ...)

        Returns:
            단어 리스트
        """
        import json
        import os

        candidates = [
            os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'vocabulary.json'),
            'data/vocabulary.json',
        ]

        for path in candidates:
            path = os.path.normpath(path)
            if os.path.exists(path):
                try:
                    with open(path, 'r', encoding='utf-8') as f:
                        all_words = json.load(f)
                    target = f'JLPT_{level}'
                    filtered = [w for w in all_words if w.get('level', '').upper() == target.upper()]
                    return filtered if filtered else all_words
                except Exception:
                    pass

        # 파일이 없으면 기본 단어 반환
        return [
            {'simplified': 'こんにちは', 'traditional': 'こんにちは', 'pinyin': 'konnichiwa',
             'definitions': ['안녕하세요', 'hello'], 'level': 'JLPT_N5', 'pitch_accent': 4},
            {'simplified': 'ありがとう', 'traditional': 'ありがとう', 'pinyin': 'arigatou',
             'definitions': ['감사합니다', 'thank you'], 'level': 'JLPT_N5', 'pitch_accent': 4},
            {'simplified': 'さようなら', 'traditional': 'さようなら', 'pinyin': 'sayounara',
             'definitions': ['안녕히 가세요', 'goodbye'], 'level': 'JLPT_N5', 'pitch_accent': 0},
        ]

    # ── 읽기/발음 변환 ────────────────────────────────────────────────────────

    def get_reading(self, word: Dict, as_romaji: bool = False) -> str:
        """
        단어 딕셔너리에서 읽기(히라가나 또는 로마자) 반환.

        Args:
            word: 어휘 딕셔너리 ({'simplified':..., 'traditional':..., 'pinyin':...})
            as_romaji: True이면 로마자, False이면 히라가나

        Returns:
            읽기 문자열
        """
        if as_romaji:
            return word.get('pinyin', '')
        return word.get('traditional', word.get('simplified', ''))

    def get_pinyin(self, text: str, with_tone: bool = True) -> str:
        """하위 호환: 단어 문자열을 받아 히라가나 읽기 반환 (어휘 검색 기반)"""
        result = self.search_word(text)
        if result:
            return result.get('traditional', text)
        return text

    # ── 피치 악센트 ───────────────────────────────────────────────────────────

    def get_pitch_pattern(self, word_dict: Dict) -> List[int]:
        """
        단어 딕셔너리에서 모라별 피치 패턴 (1=L, 2=H) 반환.

        Args:
            word_dict: 어휘 딕셔너리

        Returns:
            피치 패턴 리스트 (1=L, 2=H)
        """
        reading = word_dict.get('traditional', word_dict.get('simplified', ''))
        pitch_type = word_dict.get('pitch_accent', 0)
        morae = _split_morae(reading)
        return _pitch_pattern(len(morae), pitch_type)

    def get_tone_numbers(self, text: str) -> List[int]:
        """
        하위 호환: 텍스트를 받아 모라별 피치(1=L, 2=H) 리스트 반환.
        어휘 딕셔너리에서 일치하는 단어를 찾아 피치 악센트 계산.
        """
        word_dict = self.search_word(text)
        if word_dict:
            return self.get_pitch_pattern(word_dict)
        # 단어를 찾을 수 없으면 기본 L→H 패턴 (heiban)
        morae = _split_morae(text)
        return _pitch_pattern(len(morae), 0)

    def get_reading_with_pitch(self, text: str) -> List[Dict]:
        """
        텍스트에 대해 모라별 피치 정보 딕셔너리 리스트 반환.
        딕셔너리 키는 tone_diagram과의 호환을 위해 'syllable', 'tone_number', 'tone3' 사용.

        Args:
            text: 일본어 텍스트 (히라가나 or 한자)

        Returns:
            [{"syllable": "に", "tone_number": 1, "tone3": "ni"}, ...]
            tone_number: 1=L, 2=H
        """
        word_dict = self.search_word(text)
        reading = word_dict.get('traditional', text) if word_dict else text
        pitch_type = word_dict.get('pitch_accent', 0) if word_dict else 0

        morae = _split_morae(reading)
        pitches = _pitch_pattern(len(morae), pitch_type)
        romaji_map = self._build_romaji_map(
            word_dict.get('pinyin', '') if word_dict else ''
        )

        result = []
        for i, (mora, pitch) in enumerate(zip(morae, pitches)):
            result.append({
                "syllable": mora,
                "tone_number": pitch,   # 1=L, 2=H
                "tone3": romaji_map.get(i, mora),
            })
        return result

    # 하위 호환 alias
    def get_pinyin_with_tones(self, text: str) -> List[Dict]:
        return self.get_reading_with_pitch(text)

    def _build_romaji_map(self, romaji: str) -> Dict[int, str]:
        """로마자 문자열을 모라 인덱스 → 로마자 조각 딕셔너리로 변환 (단순 분리)."""
        parts = romaji.split()
        return {i: p for i, p in enumerate(parts)}

    def _estimate_level(self, word: str) -> str:
        if len(word) <= 2:
            return 'JLPT_N5'
        elif len(word) <= 4:
            return 'JLPT_N4'
        return 'JLPT_N3'

    def search_word(self, query: str) -> Optional[Dict]:
        """
        단어 검색 (한자, 히라가나, 로마자 모두 지원).

        Args:
            query: 검색어

        Returns:
            단어 딕셔너리 또는 None
        """
        for word in self.vocabulary:
            if (word.get('simplified') == query or
                    word.get('traditional') == query or
                    word.get('pinyin') == query):
                return word
        # 캐시된 어휘가 없으면 파일에서 로드해서 검색
        if not self.vocabulary:
            words = self.load_jlpt_words('N5')
            for word in words:
                if (word.get('simplified') == query or
                        word.get('traditional') == query or
                        word.get('pinyin') == query):
                    return word
        return None



if __name__ == "__main__":
    parser = JapaneseDataParser()

    words = parser.load_jlpt_words(level='N5')
    print(f"Loaded {len(words)} JLPT N5 words")

    for word in words[:5]:
        print(f"{word['simplified']} ({word['traditional']}) [{word['pinyin']}] - {word['definitions'][0]}")

    sample = words[0]
    print(f"\nPitch pattern for '{sample['simplified']}': {parser.get_pitch_pattern(sample)}")
    print(f"Reading with pitch: {parser.get_reading_with_pitch(sample['simplified'])}")
