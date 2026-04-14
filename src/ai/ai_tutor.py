"""
AI 튜터 모듈
Claude API를 활용한 일본어 대화 생성 및 학습 지원
API 키 없을 때는 내장 폴백 모드로 동작
"""

import os
import random
from typing import List, Dict, Optional

try:
    import anthropic
except ImportError:
    anthropic = None

MODEL = "claude-sonnet-4-5-20250929"

# ── 폴백용 내장 대화 패턴 ────────────────────────────────────────────────────
_FALLBACK_RESPONSES = [
    {
        "triggers": ["こんにちは", "안녕", "hello", "hi"],
        "response": "こんにちは！よろしくお願いします！(Konnichiwa! Yoroshiku onegaishimasu!)\n**안녕하세요! 잘 부탁드립니다!**\n\n일본어 연습을 시작해봐요. 오늘 날씨 이야기를 해볼까요? 試してみよう：今日の天気はどうですか？(Kyou no tenki wa dou desu ka?) — 오늘 날씨 어때요?",
    },
    {
        "triggers": ["ありがとう", "감사", "고마워"],
        "response": "どういたしまして！(Dou itashimashite!) **천만에요!**\n\n자연스러운 표현이에요! 비슷한 표현: ありがとうございます (Arigatou gozaimasu) — 더 정중한 감사 표현.",
    },
    {
        "triggers": ["さようなら", "バイ", "bye", "안녕히"],
        "response": "さようなら！(Sayounara!) **안녕히 가세요!**\n\n오늘 연습 정말 잘 하셨어요! 내일 또 만나요~ またね！(Mata ne!)",
    },
    {
        "triggers": ["私", "나는", "저는", "わたし"],
        "response": "いいですね！(Ii desu ne!) **좋아요!**\n\n「私」(Watashi)는 「나/저」라는 뜻이에요. 자기소개를 해보세요:\n私の名前は___です。(Watashi no namae wa ___ desu.) — 제 이름은 ___입니다.\n私は学生です。(Watashi wa gakusei desu.) — 저는 학생입니다.",
    },
    {
        "triggers": ["食べ", "たべ", "食", "먹", "food", "음식"],
        "response": "何が食べたいですか？(Nani ga tabetai desu ka?) **무엇을 먹고 싶나요?**\n\n食べ物 단어:\n- ご飯 (gohan) — 밥\n- ラーメン (raamen) — 라면\n- お寿司 (osushi) — 스시\n\n私は___が好きです。(Watashi wa ___ ga suki desu.) 라고 말해보세요!",
    },
    {
        "triggers": ["勉強", "공부", "べんきょう", "study", "배우"],
        "response": "日本語の勉強は楽しいですよ！(Nihongo no benkyou wa tanoshii desu yo!) **일본어 공부는 즐거워요!**\n\n학습 팁:\n1. 매일 히라가나/카타카나 복습\n2. 실생활 표현부터 시작\n3. 피치 악센트에 귀 기울이기\n\n頑張って！(Ganbatte!) — 화이팅!",
    },
    {
        "triggers": ["天気", "てんき", "날씨", "weather"],
        "response": "今日の天気はどうですか？(Kyou no tenki wa dou desu ka?) **오늘 날씨 어때요?**\n\n날씨 표현:\n- 晴れ (hare) — 맑음\n- 雨 (ame) — 비\n- 暑い (atsui) — 덥다\n- 寒い (samui) — 춥다",
    },
    {
        "triggers": ["いくら", "얼마", "가격", "price", "お金", "おかね"],
        "response": "これはいくらですか？(Kore wa ikura desu ka?) **이것은 얼마예요?**\n\n쇼핑 표현:\n- 高い (takai) — 비싸다\n- 安い (yasui) — 싸다\n- 割引 (waribiki) — 할인\n\n숫자 연습: 一二三四五 (ichi ni san shi go)",
    },
]

_DEFAULT_RESPONSES = [
    "いいですね！(Ii desu ne!) **좋아요!** 계속 연습해봐요.\n\n일본어로 한 문장 더 말해보세요. 예를 들어:\n- 今日はとても楽しいです。(Kyou wa totemo tanoshii desu.) — 오늘 정말 즐거워요.\n- 日本語は面白いです。(Nihongo wa omoshiroi desu.) — 일본어는 재미있어요.",
    "上手ですよ！(Jouzu desu yo!) **잘 하고 있어요!**\n\n더 연습해볼까요? 오늘 배운 단어를 사용해서 문장을 만들어보세요!",
    "頑張ってください！(Ganbatte kudasai!) **계속 화이팅!**\n\n궁금한 표현이 있으면 한국어로 물어봐도 돼요. 제가 일본어 표현을 알려드릴게요!",
    "素晴らしい！(Subarashii!) **훌륭해요!**\n\n팁: 큰 소리로 따라 읽으면 발음이 빨리 늘어요. ピッチアクセント(피치 악센트)에 주의하면서 연습해보세요!",
]


def _fallback_chat(user_input: str) -> Dict:
    """API 없이 동작하는 내장 폴백 대화"""
    lower = user_input.lower()
    for pattern in _FALLBACK_RESPONSES:
        if any(t in lower for t in pattern["triggers"]):
            return {
                "response": pattern["response"],
                "suggestions": ["더 많은 표현을 연습해보세요!"],
                "corrections": [],
                "fallback": True,
            }
    return {
        "response": random.choice(_DEFAULT_RESPONSES),
        "suggestions": [],
        "corrections": [],
        "fallback": True,
    }


class JapaneseAITutor:
    """일본어 AI 튜터"""

    def __init__(self, api_key: Optional[str] = None):
        self.conversation_history: List[Dict] = []
        self.client = None

        if anthropic is None:
            return

        key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
        if not key:
            return

        try:
            self.client = anthropic.Anthropic(api_key=key)
        except Exception:
            self.client = None

    @property
    def has_api(self) -> bool:
        return self.client is not None

    def chat_practice(self, user_input: str, context: str = "") -> Dict:
        """대화 연습 - API 없으면 폴백 모드"""
        if not self.has_api:
            return _fallback_chat(user_input)

        self.conversation_history.append({"role": "user", "content": user_input})

        system_prompt = """당신은 친절한 일본어 회화 선생님입니다.
학생과 일본어로 대화하면서 자연스럽게 교정해주세요.

규칙:
1. 학생의 일본어에 문법 오류가 있으면 정중하게 고쳐주세요
2. 더 자연스러운 표현을 제안해주세요
3. 일본어로 대화하되 히라가나 읽기와 한국어 번역을 함께 제공하세요
4. 격려하고 긍정적인 피드백을 주세요
5. 응답은 200자 이내로 간결하게 해주세요

""" + context

        try:
            messages = self.conversation_history[-6:]
            response = self.client.messages.create(
                model=MODEL,
                max_tokens=800,
                system=system_prompt,
                messages=messages,
            )
            text = response.content[0].text
            self.conversation_history.append({"role": "assistant", "content": text})
            return {
                "response": text,
                "suggestions": [],
                "corrections": [],
                "fallback": False,
            }
        except anthropic.AuthenticationError:
            self.client = None
            return _fallback_chat(user_input)
        except Exception as e:
            print(f"API Error: {e}")
            return _fallback_chat(user_input)

    def generate_dialogue(self, vocabulary: List[str],
                          level: str = "beginner", situation: str = "일상") -> List[Dict]:
        if not self.has_api:
            return self._generate_simple_dialogue(vocabulary)

        prompt = f"""단어 목록: {', '.join(vocabulary)}
난이도: {level}, 상황: {situation}

다음 형식으로 대화 3개를 JSON 배열로 만들어주세요:
[{{"context":"상황설명","japanese":"일본어","romaji":"로마자","korean":"번역","grammar_note":"문법"}}]
JSON만 출력하세요."""

        try:
            msg = self.client.messages.create(
                model=MODEL, max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )
            import json, re
            raw = msg.content[0].text
            match = re.search(r'\[.*\]', raw, re.DOTALL)
            if match:
                return json.loads(match.group())
        except Exception as e:
            print(f"API Error: {e}")
        return self._generate_simple_dialogue(vocabulary)

    def explain_grammar(self, sentence: str) -> str:
        if not self.has_api:
            return f"**'{sentence}'** 문장 분석\n\nAI 문법 설명은 ANTHROPIC_API_KEY 설정 후 이용할 수 있습니다.\n\n기본 팁: 일본어 어순은 주어+목적어+동사(SOV)입니다."

        prompt = f"""일본어 문장 '{sentence}'의 문법을 초보자 수준으로 한국어로 설명해주세요.
문장구조, 주요 문법포인트, 예문 2개, 흔한 실수를 포함해주세요. 300자 이내로."""

        try:
            msg = self.client.messages.create(
                model=MODEL, max_tokens=600,
                messages=[{"role": "user", "content": prompt}]
            )
            return msg.content[0].text
        except Exception as e:
            print(f"API Error: {e}")
            return "문법 설명을 생성할 수 없습니다."

    def generate_exercises(self, grammar_point: str, count: int = 5) -> List[Dict]:
        if not self.has_api:
            return []
        try:
            msg = self.client.messages.create(
                model=MODEL, max_tokens=1500,
                messages=[{"role": "user", "content":
                    f"'{grammar_point}' 문법 연습문제 {count}개를 JSON으로 만들어주세요. "
                    f'[{{"type":"","question":"","choices":[],"answer":"","explanation":""}}] 형식으로.'}]
            )
            import json, re
            raw = msg.content[0].text
            match = re.search(r'\[.*\]', raw, re.DOTALL)
            if match:
                return json.loads(match.group())
        except Exception as e:
            print(f"API Error: {e}")
        return []

    def _generate_simple_dialogue(self, vocabulary: List[str]) -> List[Dict]:
        patterns = [
            {"context": "인사", "japanese": "こんにちは！", "romaji": "Konnichiwa!", "korean": "안녕하세요!", "grammar_note": "기본 인사"},
            {"context": "감사", "japanese": "ありがとうございます。", "romaji": "Arigatou gozaimasu.", "korean": "감사합니다.", "grammar_note": "정중한 감사 표현"},
            {"context": "작별", "japanese": "さようなら！", "romaji": "Sayounara!", "korean": "안녕히 가세요!", "grammar_note": "작별 인사"},
        ]
        return patterns[:max(1, min(3, len(vocabulary)))]

