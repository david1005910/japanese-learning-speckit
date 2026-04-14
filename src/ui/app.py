"""
Streamlit 웹 인터페이스 - AI 기반 일본어 학습 프로그램
spec-kit 사양에 따른 풀스택 구현
"""

import streamlit as st
import sys
import os
import json
import pandas as pd
import plotly.express as px

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# .env 자동 로드
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), '..', '..', '.env'))
except ImportError:
    pass

from src.core.data_parser import JapaneseDataParser
from src.core.lesson_manager import LessonManager
from src.core.progress_tracker import ProgressTracker
from src.ai.ai_tutor import JapaneseAITutor
from src.ai.agents import OrchestratorAgent, EvalAgent
from src.speech.speech_handler import SpeechHandler
from src.learning.gamification import GamificationSystem, calculate_level, xp_progress_in_level
from src.learning.spaced_repetition import SpacedRepetitionSystem
from src.ui.tone_diagram import (
    render_all_tones_chart, render_word_tone_diagram,
    tone_indicator_html, TONE_COLORS, TONE_NAMES_KR,
    PITCH_TYPE_NAMES,
)

st.set_page_config(
    page_title="일본어 학습",
    page_icon="🇯🇵",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── CSS 스타일 (Gooey / Liquid Morphism) ──────────────────────────────────────
st.markdown("""
<style>
/* ── 최상단 흰색 공백 제거 ── */
html, body {
    background: linear-gradient(135deg, #f97316 0%, #ec4899 35%, #8b5cf6 65%, #3b82f6 100%) !important;
    margin: 0 !important; padding: 0 !important;
}
[data-testid="stDecoration"] { display: none !important; }
[data-testid="stHeader"],
.stAppHeader, .stAppViewBlockContainer ~ div {
    background: transparent !important;
    border-bottom: none !important;
}
#MainMenu { visibility: hidden; }
header { background: transparent !important; }

/* ── 전체 배경: 활기찬 액체 그라디언트 + 블롭 ── */
.stApp {
    background: linear-gradient(135deg, #f97316 0%, #ec4899 35%, #8b5cf6 65%, #3b82f6 100%) !important;
    min-height: 100vh;
    position: relative;
    overflow-x: hidden;
}
/* 장식용 블롭 ── */
.stApp::before {
    content: '';
    position: fixed;
    top: -80px; left: -80px;
    width: 320px; height: 320px;
    background: radial-gradient(circle, rgba(249,115,22,0.55) 0%, transparent 70%);
    border-radius: 60% 40% 30% 70% / 60% 30% 70% 40%;
    filter: blur(40px);
    pointer-events: none;
    z-index: 0;
    animation: blobFloat 8s ease-in-out infinite alternate;
}
.stApp::after {
    content: '';
    position: fixed;
    bottom: -80px; right: -60px;
    width: 280px; height: 280px;
    background: radial-gradient(circle, rgba(59,130,246,0.55) 0%, transparent 70%);
    border-radius: 40% 60% 70% 30% / 40% 70% 30% 60%;
    filter: blur(45px);
    pointer-events: none;
    z-index: 0;
    animation: blobFloat 10s ease-in-out infinite alternate-reverse;
}
@keyframes blobFloat {
    0%   { transform: translate(0,0) scale(1); }
    100% { transform: translate(30px,20px) scale(1.08); }
}

/* ── 사이드바 액체 패널 ── */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, rgba(255,255,255,0.22) 0%, rgba(255,255,255,0.10) 100%) !important;
    backdrop-filter: blur(18px) !important;
    -webkit-backdrop-filter: blur(18px) !important;
    border-right: 1px solid rgba(255,255,255,0.30) !important;
    box-shadow: 4px 0 32px rgba(236,72,153,0.20), inset 0px 1px 2px rgba(255,255,255,0.35);
    border-radius: 0 32px 32px 0 !important;
}
section[data-testid="stSidebar"] * { color: #fff !important; text-shadow: 0 1px 4px rgba(0,0,0,0.25); }

/* ── 메인 컨텐츠 액체 패널 ── */
[data-testid="stMainBlockContainer"] {
    background: linear-gradient(135deg, rgba(255,255,255,0.25) 0%, rgba(255,255,255,0.10) 100%);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border-radius: 32px;
    border: 1px solid rgba(255,255,255,0.32);
    box-shadow: 0px 12px 32px rgba(0,0,0,0.18),
                inset 0px 1px 2px rgba(255,255,255,0.35);
    padding: 28px !important;
    margin: 12px !important;
    position: relative;
    overflow: visible;
}
/* 패널 상단 광택 하이라이트 */
[data-testid="stMainBlockContainer"]::before {
    content: '';
    position: absolute; top: 0; left: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, rgba(255,255,255,0.4) 0%, rgba(255,255,255,0) 100%);
    border-radius: 32px 32px 0 0;
    pointer-events: none;
}

/* ── 글자 색상 ── */
.stApp, .stApp p, .stApp label, .stApp h1, .stApp h2, .stApp h3,
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] span {
    color: #fff !important;
    text-shadow: 0px 2px 4px rgba(0,0,0,0.28);
}

/* ── 버튼 ── */
.stButton > button {
    background: linear-gradient(135deg, rgba(255,255,255,0.30) 0%, rgba(255,255,255,0.12) 100%) !important;
    border: 1px solid rgba(255,255,255,0.38) !important;
    border-radius: 18px !important;
    color: #fff !important;
    text-shadow: 0 1px 3px rgba(0,0,0,0.25) !important;
    backdrop-filter: blur(10px) !important;
    box-shadow: 0 6px 20px rgba(0,0,0,0.16), inset 0px 1px 2px rgba(255,255,255,0.40) !important;
    transition: all 0.22s ease;
    font-weight: 600;
}
.stButton > button:hover {
    background: linear-gradient(135deg, rgba(255,255,255,0.45) 0%, rgba(255,255,255,0.22) 100%) !important;
    box-shadow: 0 10px 28px rgba(236,72,153,0.35), inset 0px 1px 2px rgba(255,255,255,0.5) !important;
    transform: translateY(-1px);
}
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, rgba(236,72,153,0.75) 0%, rgba(139,92,246,0.75) 100%) !important;
    box-shadow: 0 8px 24px rgba(236,72,153,0.40), inset 0px 1px 2px rgba(255,255,255,0.35) !important;
}

/* ── 입력 필드 (글자색 강제 지정) ── */
input, input:focus, input:active,
textarea, textarea:focus, textarea:active {
    color: #fff !important;
    -webkit-text-fill-color: #fff !important;
    background: rgba(30, 10, 60, 0.82) !important;
}
input::placeholder, textarea::placeholder {
    color: rgba(255, 210, 235, 0.55) !important;
    -webkit-text-fill-color: rgba(255, 210, 235, 0.55) !important;
    opacity: 1 !important;
}
.stTextInput input, .stTextArea textarea,
[data-baseweb="input"] input, [data-baseweb="textarea"] textarea,
[data-baseweb="base-input"] input, [data-baseweb="base-input"] textarea {
    background: rgba(30, 10, 60, 0.82) !important;
    border: 1px solid rgba(255,255,255,0.30) !important;
    border-radius: 14px !important;
    color: #fff !important;
    -webkit-text-fill-color: #fff !important;
    caret-color: #f9a8d4 !important;
    backdrop-filter: blur(10px) !important;
}
[data-baseweb="base-input"], [data-baseweb="input"], [data-baseweb="textarea"] {
    background: rgba(30, 10, 60, 0.82) !important;
    border-radius: 14px !important;
}

/* ── Selectbox 드롭다운 ── */
[data-baseweb="select"] > div,
[data-baseweb="select"] [class*="ValueContainer"],
div[data-baseweb="select"] {
    background: rgba(30, 10, 60, 0.82) !important;
    border: 1px solid rgba(255,255,255,0.28) !important;
    border-radius: 14px !important;
}
[data-baseweb="select"] span,
[data-baseweb="select"] div,
[data-baseweb="select"] [class*="singleValue"],
[data-baseweb="select"] [class*="placeholder"] {
    color: #fff !important;
    -webkit-text-fill-color: #fff !important;
}
[data-baseweb="menu"], [data-baseweb="popover"],
[data-baseweb="popover"] > div,
[data-baseweb="menu"] ul {
    background: rgba(25, 8, 55, 0.97) !important;
    border: 1px solid rgba(255,255,255,0.20) !important;
    border-radius: 14px !important;
}
[role="option"], [role="option"] span, [role="option"] div {
    color: #fff !important; -webkit-text-fill-color: #fff !important;
    background: transparent !important;
}
[role="option"]:hover, [aria-selected="true"] {
    background: rgba(255,255,255,0.15) !important;
}
/* 사이드바 내 드롭다운 리스트 배경 보장 */
section[data-testid="stSidebar"] [data-baseweb="popover"],
section[data-testid="stSidebar"] [data-baseweb="menu"],
section[data-testid="stSidebar"] ul[role="listbox"] {
    background: rgba(25, 8, 55, 0.97) !important;
}
section[data-testid="stSidebar"] [role="option"],
section[data-testid="stSidebar"] [role="option"] * {
    color: #fff !important; -webkit-text-fill-color: #fff !important;
}
/* 전역 popover / listbox */
ul[role="listbox"],
ul[role="listbox"] li,
ul[role="listbox"] li *,
div[data-baseweb="popover"] ul,
div[data-baseweb="popover"] ul li,
div[data-baseweb="popover"] ul li * {
    background: rgba(25, 8, 55, 0.97) !important;
    color: #fff !important;
    -webkit-text-fill-color: #fff !important;
}
ul[role="listbox"] li[aria-selected="true"],
ul[role="listbox"] li:hover {
    background: rgba(255,255,255,0.15) !important;
}

/* ── chat input ── */
[data-testid="stChatInput"] > div,
[data-testid="stChatInputContainer"] {
    background: rgba(30, 10, 50, 0.65) !important;
    border: 1px solid rgba(255,255,255,0.28) !important;
    border-radius: 24px !important;
    box-shadow: 0 6px 20px rgba(0,0,0,0.18), inset 0px 1px 2px rgba(255,255,255,0.25) !important;
}
[data-testid="stChatInput"] textarea {
    color: #fff !important;
    caret-color: #f9a8d4 !important;
    background: transparent !important;
}
[data-testid="stChatInput"] textarea::placeholder {
    color: rgba(255, 220, 240, 0.55) !important;
}

/* ── 메트릭 카드 ── */
[data-testid="stMetric"] {
    background: linear-gradient(135deg, rgba(255,255,255,0.22) 0%, rgba(255,255,255,0.10) 100%);
    backdrop-filter: blur(14px);
    border: 1px solid rgba(255,255,255,0.30);
    border-radius: 24px;
    padding: 14px 18px;
    box-shadow: 0px 8px 24px rgba(0,0,0,0.15),
                inset 0px 1px 2px rgba(255,255,255,0.30);
}
[data-testid="stMetricValue"] { color: #fde68a !important; font-weight: 700; text-shadow: 0 2px 8px rgba(249,115,22,0.45); }
[data-testid="stMetricLabel"] { color: rgba(255,255,255,0.85) !important; }

/* ── 단어 카드 ── */
.word-card {
    background: linear-gradient(135deg, rgba(255,255,255,0.25) 0%, rgba(255,255,255,0.10) 100%);
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    border: 1px solid rgba(255,255,255,0.32);
    border-radius: 28px;
    padding: 32px;
    color: #fff;
    text-align: center;
    margin-bottom: 16px;
    box-shadow: 0px 12px 32px rgba(0,0,0,0.18),
                inset 0px 1px 2px rgba(255,255,255,0.38);
    text-shadow: 0px 2px 4px rgba(0,0,0,0.28);
    position: relative;
    overflow: hidden;
}
.word-card::before {
    content: '';
    position: absolute; top: 0; left: 0; right: 0; height: 2px;
    background: linear-gradient(90deg, rgba(255,255,255,0.5) 0%, rgba(255,255,255,0) 100%);
    border-radius: 28px 28px 0 0;
}
.word-card .japanese { font-size: 3rem; font-weight: bold; color: #fff; text-shadow: 0 2px 12px rgba(236,72,153,0.5); }
.word-card .reading  { font-size: 1.2rem; margin-top: 6px; color: #fde68a; text-shadow: 0 1px 4px rgba(0,0,0,0.3); }

/* ── XP 바 ── */
.xp-bar  { height: 12px; border-radius: 8px; background: rgba(255,255,255,0.18); overflow: hidden; }
.xp-fill { height: 12px; border-radius: 8px;
           background: linear-gradient(90deg, #f97316, #ec4899, #8b5cf6, #3b82f6);
           box-shadow: 0 0 12px rgba(236,72,153,0.6); }

/* ── 뱃지 ── */
.badge-unlocked {
    background: linear-gradient(135deg, rgba(255,215,0,0.35) 0%, rgba(249,115,22,0.25) 100%);
    border: 1px solid rgba(255,215,0,0.55);
    border-radius: 18px; padding: 8px 16px; margin: 4px;
    display: inline-block; color: #fde68a !important;
    backdrop-filter: blur(10px);
    box-shadow: 0 4px 14px rgba(249,115,22,0.30), inset 0 1px 1px rgba(255,255,255,0.30);
    text-shadow: 0 1px 3px rgba(0,0,0,0.3);
}
.badge-locked {
    background: rgba(255,255,255,0.10);
    border: 1px solid rgba(255,255,255,0.18);
    border-radius: 18px; padding: 8px 16px; margin: 4px;
    display: inline-block; opacity: 0.40; backdrop-filter: blur(8px);
}

/* ── metric-card ── */
.metric-card {
    background: linear-gradient(135deg, rgba(255,255,255,0.22) 0%, rgba(255,255,255,0.10) 100%);
    backdrop-filter: blur(14px);
    border: 1px solid rgba(255,255,255,0.28);
    border-radius: 24px; padding: 18px;
    box-shadow: 0px 8px 24px rgba(0,0,0,0.15), inset 0 1px 2px rgba(255,255,255,0.28);
    color: #fff !important;
}

/* ── 교정/제안 박스 ── */
.correction-box {
    background: linear-gradient(135deg, rgba(251,191,36,0.20) 0%, rgba(245,158,11,0.10) 100%);
    border-left: 4px solid rgba(251,191,36,0.80);
    backdrop-filter: blur(10px);
    border-radius: 14px; padding: 14px; margin: 8px 0;
    color: #fde68a !important;
    box-shadow: 0 4px 14px rgba(245,158,11,0.18);
}
.suggestion-box {
    background: linear-gradient(135deg, rgba(52,211,153,0.20) 0%, rgba(16,185,129,0.10) 100%);
    border-left: 4px solid rgba(52,211,153,0.80);
    backdrop-filter: blur(10px);
    border-radius: 14px; padding: 14px; margin: 8px 0;
    color: #a7f3d0 !important;
    box-shadow: 0 4px 14px rgba(16,185,129,0.18);
}

/* ── expander ── */
[data-testid="stExpander"] {
    background: linear-gradient(135deg, rgba(255,255,255,0.14) 0%, rgba(255,255,255,0.06) 100%) !important;
    border: 1px solid rgba(255,255,255,0.22) !important;
    border-radius: 20px !important;
    backdrop-filter: blur(12px) !important;
    box-shadow: 0 4px 16px rgba(0,0,0,0.12) !important;
}

/* ── info/success/warning 박스 ── */
[data-testid="stAlert"] {
    background: linear-gradient(135deg, rgba(255,255,255,0.18) 0%, rgba(255,255,255,0.08) 100%) !important;
    border: 1px solid rgba(255,255,255,0.28) !important;
    border-radius: 18px !important;
    backdrop-filter: blur(10px) !important;
    color: #fff !important;
    box-shadow: 0 4px 16px rgba(0,0,0,0.12) !important;
}

/* ── chat 메시지 ── */
[data-testid="stChatMessage"] {
    background: linear-gradient(135deg, rgba(255,255,255,0.18) 0%, rgba(255,255,255,0.08) 100%) !important;
    border: 1px solid rgba(255,255,255,0.25) !important;
    border-radius: 20px !important;
    backdrop-filter: blur(12px) !important;
    box-shadow: 0 6px 20px rgba(0,0,0,0.14), inset 0 1px 2px rgba(255,255,255,0.28) !important;
}
</style>
""", unsafe_allow_html=True)

# ─── 영어 에러 메시지 → 한국어 자동 치환 (iframe JS로 parent DOM 접근) ────────
import streamlit.components.v1 as components
components.html("""
<script>
(function() {
    var doc = window.parent.document;
    var translations = {
        "An error has occurred, please try again.": "오류가 발생했습니다. 다시 시도해주세요.",
        "An error has occurred": "오류가 발생했습니다",
        "An error occurred while recording.": "녹음 중 오류가 발생했습니다.",
        "Could not start recording.": "녹음을 시작할 수 없습니다.",
        "Permission denied": "권한이 거부되었습니다",
        "Microphone access denied": "마이크 접근이 거부되었습니다",
        "No recording yet": "아직 녹음이 없습니다",
        "Press to record": "녹음하려면 클릭",
        "Recording...": "녹음 중..."
    };
    function replaceText(node) {
        if (node.nodeType === 3) {
            for (var en in translations) {
                if (node.textContent.indexOf(en) !== -1) {
                    node.textContent = node.textContent.replace(en, translations[en]);
                }
            }
        } else {
            for (var i = 0; i < node.childNodes.length; i++) {
                replaceText(node.childNodes[i]);
            }
        }
    }
    function scanIframes() {
        var iframes = doc.querySelectorAll('iframe');
        iframes.forEach(function(iframe) {
            try {
                var iframeDoc = iframe.contentDocument || iframe.contentWindow.document;
                replaceText(iframeDoc.body);
                new MutationObserver(function(muts) {
                    muts.forEach(function(m) {
                        m.addedNodes.forEach(replaceText);
                        if (m.type === 'characterData') replaceText(m.target);
                    });
                }).observe(iframeDoc.body, {childList: true, subtree: true, characterData: true});
            } catch(e) {}
        });
    }
    replaceText(doc.body);
    var obs = new MutationObserver(function(muts) {
        muts.forEach(function(m) {
            m.addedNodes.forEach(function(n) {
                replaceText(n);
                if (n.tagName === 'IFRAME') {
                    setTimeout(scanIframes, 200);
                }
            });
            if (m.type === 'characterData') replaceText(m.target);
        });
    });
    obs.observe(doc.body, {childList: true, subtree: true, characterData: true});
    setInterval(scanIframes, 2000);
})();
</script>
""", height=0)

# ─── 초기화 ────────────────────────────────────────────────────────────────────
_CACHE_VERSION = 3  # bump to invalidate st.cache_resource

@st.cache_resource
def init_resources(_v=_CACHE_VERSION):
    parser = JapaneseDataParser()
    tracker = ProgressTracker('database/learning_progress.db')
    gamification = GamificationSystem(tracker)
    srs = SpacedRepetitionSystem(tracker)
    speech = SpeechHandler('audio_cache')
    ai_tutor = JapaneseAITutor()
    orchestrator = OrchestratorAgent(tracker)
    eval_agent = EvalAgent()
    vocabulary = parser.load_jlpt_words(level='N5')
    lesson_manager = LessonManager(vocabulary)
    return {
        "parser": parser,
        "tracker": tracker,
        "gamification": gamification,
        "srs": srs,
        "speech": speech,
        "ai_tutor": ai_tutor,
        "orchestrator": orchestrator,
        "eval_agent": eval_agent,
        "vocabulary": vocabulary,
        "lesson_manager": lesson_manager,
    }


res = init_resources()


def get(key):
    return res[key]


@st.cache_data(ttl=5)
def _cached_statistics():
    return get("tracker").get_statistics()


@st.cache_data(ttl=5)
def _cached_level_info():
    return get("gamification").get_level_info()


@st.cache_data(ttl=30)
def _cached_learning_curve(days: int):
    return get("tracker").get_learning_curve(days)


# ─── 사이드바 ─────────────────────────────────────────────────────────────────
_PAGES = ["🏠 홈", "📚 단어 학습", "🎙️ 발음 연습", "🔄 간격 복습 (SRS)", "💬 AI 회화", "📝 퀴즈", "📊 진도 확인", "🏆 업적"]


def nav_to(page: str):
    """페이지 이동 헬퍼: 중간 키에 저장 후 rerun — selectbox 렌더 전에 적용."""
    st.session_state["_nav_target"] = page
    st.rerun()


def render_sidebar():
    with st.sidebar:
        st.markdown(
            "<div style='font-size:0.85rem; opacity:0.6; margin-bottom:2px;'>"
            "&copy; David HS Kim</div>",
            unsafe_allow_html=True,
        )
        st.title("🇯🇵 일본어 학습")
        st.markdown("---")

        level_info = _cached_level_info()
        level = level_info["level"]
        xp_cur = level_info["current_in_level"]
        xp_tot = level_info["xp_for_next_level"]
        pct = level_info["progress_percent"]
        streak = level_info["current_streak"]

        st.markdown(f"### Lv.{level} 학습자")
        st.markdown(f"""
<div class="xp-bar">
  <div class="xp-fill" style="width:{pct}%"></div>
</div>
<small>{xp_cur} / {xp_tot} XP</small>
""", unsafe_allow_html=True)

        if streak > 0:
            st.markdown(f"🔥 **{streak}일 연속 학습 중!**")

        st.markdown("---")

        if "_nav_target" in st.session_state:
            st.session_state["sidebar_sel"] = st.session_state.pop("_nav_target")
        elif "sidebar_sel" not in st.session_state:
            st.session_state["sidebar_sel"] = "🏠 홈"

        menu = st.selectbox(
            "메뉴",
            _PAGES,
            label_visibility="collapsed",
            key="sidebar_sel",
        )
        return menu


# ─── 홈 ───────────────────────────────────────────────────────────────────────
def show_home():
    st.title("🇯🇵 일본어 학습 프로그램에 오신 것을 환영합니다!")
    st.markdown("AI 기반 · 간격 반복 · 게임화 학습")

    streak_result = get("gamification").update_streak()
    if not streak_result.get("already_done"):
        st.success(f"🔥 오늘도 학습 시작! 현재 연속: {streak_result.get('current_streak', 1)}일")

    stats = _cached_statistics()
    level_info = _cached_level_info()

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("레벨", f"Lv.{level_info['level']}", delta=f"{level_info['total_xp']} XP")
    with c2:
        st.metric("마스터 단어", f"{stats['mastered_words']}개", delta=f"총 {stats['total_words_learned']}개")
    with c3:
        st.metric("연속 학습", f"{stats['current_streak']}일", delta=f"최고 {stats['longest_streak']}일")
    with c4:
        st.metric("평균 퀴즈", f"{stats['average_quiz_score']:.1f}점")

    st.markdown("---")
    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("📚 단어 학습 시작", use_container_width=True, type="primary"):
            nav_to("📚 단어 학습")
    with c2:
        due = len(get("srs").get_due_cards(50))
        if st.button(f"🔄 복습하기 ({due}개 대기)", use_container_width=True):
            nav_to("🔄 간격 복습 (SRS)")
    with c3:
        if st.button("💬 AI와 대화하기", use_container_width=True):
            nav_to("💬 AI 회화")

    curve = _cached_learning_curve(30)
    if curve:
        df = pd.DataFrame(curve, columns=["날짜", "세션수", "평균점수"])
        df["평균점수"] = df["평균점수"].fillna(0)
        fig = px.area(df, x="날짜", y="평균점수", title="최근 30일 학습 추이", markers=True,
                      color_discrete_sequence=["#764ba2"])
        fig.update_layout(height=250, margin=dict(l=0, r=0, t=30, b=0))
        st.plotly_chart(fig, use_container_width=True)


# ─── 단어 학습 ─────────────────────────────────────────────────────────────────
def show_vocabulary_lesson():
    st.header("📚 단어 학습")

    vocab = get("vocabulary")

    if "lesson_words" not in st.session_state:
        c1, c2 = st.columns([1, 2])
        with c1:
            words_per_lesson = st.select_slider("레슨당 단어 수", [10, 20, 30, 50, 100], value=30)
        with c2:
            total_lessons = max(1, len(vocab) // words_per_lesson)
            if total_lessons > 1:
                lesson_num = st.slider(
                    "레슨 선택", 0, total_lessons - 1, 0,
                    help=f"총 {total_lessons}개 레슨 (레슨당 {words_per_lesson}단어, 총 {len(vocab)}단어)"
                )
            else:
                lesson_num = 0
                st.info(f"📖 레슨 1 (전체 {len(vocab)}단어, {words_per_lesson}단어/레슨으로 1개 레슨)")

        if st.button("📖 레슨 시작", type="primary", use_container_width=True):
            words = get("lesson_manager").get_lesson(lesson_num, words_per_lesson)
            if not words:
                st.warning("이 레슨에 단어가 없습니다.")
                return
            if "lesson_words" in st.session_state:
                for j in range(len(st.session_state.lesson_words)):
                    for pfx in ("learned_", "show_def_", "tts_bytes_"):
                        st.session_state.pop(f"{pfx}{j}", None)
            session_id = get("tracker").start_session(lesson_num)
            st.session_state.lesson_words = words
            st.session_state.lesson_session_id = session_id
            st.session_state.lesson_learned = {}
            st.session_state.lesson_idx = 0
            st.rerun()

        st.info("레슨 번호를 선택하고 시작 버튼을 누르세요.")
        return

    words = st.session_state.lesson_words
    total = len(words)

    if "lesson_idx" not in st.session_state:
        st.session_state.lesson_idx = 0

    idx = st.session_state.lesson_idx
    learned_count = sum(1 for v in st.session_state.lesson_learned.values() if v)

    # ── 상단 네비게이션 ─────────────────────────────────────────────────────────
    nav_l, nav_mid, nav_r = st.columns([1, 6, 1])
    with nav_l:
        if idx > 0:
            if st.button("⬅️", use_container_width=True, help="이전 단어"):
                st.session_state.pop(f"tts_bytes_{idx}", None)
                st.session_state.pop(f"show_def_{idx}", None)
                st.session_state.lesson_idx = idx - 1
                st.rerun()
    with nav_mid:
        st.progress(idx / total, text=f"{idx + 1} / {total} 단어  |  외운 단어: {learned_count}개")
    with nav_r:
        if idx < total:
            if st.button("➡️", use_container_width=True, help="다음 단어"):
                st.session_state.pop(f"tts_bytes_{idx}", None)
                st.session_state.pop(f"show_def_{idx}", None)
                st.session_state.lesson_idx = min(idx + 1, total)
                st.rerun()

    # ── 완료 화면 ──────────────────────────────────────────────────────────────
    if idx >= total:
        st.success(f"🎉 모든 단어를 학습했습니다! (외운 단어: {learned_count}/{total}개)")
        if st.button("🎓 레슨 완료 및 저장", type="primary", use_container_width=True):
            get("tracker").end_session(
                st.session_state.lesson_session_id, learned_count, None
            )
            new_achievements = get("gamification").check_achievements()
            if new_achievements:
                for ach in new_achievements:
                    st.balloons()
                    st.success(f"🏆 업적: {ach['icon']} {ach['name']}")
            for j in range(total):
                st.session_state.pop(f"show_def_{j}", None)
            for k in ["lesson_words", "lesson_session_id", "lesson_learned", "lesson_idx"]:
                st.session_state.pop(k, None)
            st.rerun()
        if st.button("🔁 처음부터 다시", use_container_width=True):
            st.session_state.lesson_idx = 0
            st.rerun()
        return

    word = words[idx]
    defs = word.get("definitions", [])
    kanji_form = word["simplified"]          # 한자 표기 (또는 카나)
    reading_form = word.get("traditional", kanji_form)  # 히라가나 읽기
    is_kana_only = (kanji_form == reading_form)
    is_learned = st.session_state.lesson_learned.get(idx, False)

    # ── 히라가나 읽기 + 피치 배지 ──────────────────────────────────────────────
    syllables = get("parser").get_reading_with_pitch(kanji_form)
    pitch_badges = " ".join(tone_indicator_html(s["tone_number"]) for s in syllables)
    romaji = word.get("pinyin", "")
    st.markdown(
        f"<div style='text-align:center; font-size:1rem; opacity:0.85; margin-bottom:4px;'>"
        f"{reading_form} {pitch_badges}"
        f" &nbsp;|&nbsp; {romaji}"
        f" &nbsp;|&nbsp; {idx+1}/{total}</div>",
        unsafe_allow_html=True,
    )

    # ── 단어 카드: 한자 / 히라가나 비교 ──────────────────────────────────────
    if is_kana_only:
        st.markdown(
            f"<div class='word-card' style='text-align:center;'>"
            f"<div style='font-size:4.5rem; font-weight:900; color:#fff; line-height:1;'>{kanji_form}</div>"
            f"<div style='font-size:0.78rem; color:#86efac; margin-top:10px; font-weight:600;'>"
            f"✅ 히라가나/카타카나 표기 — 한자 없이 가나로만 씁니다</div></div>",
            unsafe_allow_html=True,
        )
    else:
        col_k, col_arrow, col_h = st.columns([5, 1, 5])
        with col_k:
            st.markdown(
                f"<div class='word-card' style='text-align:center; border-color:rgba(147,197,253,0.5);'>"
                f"<div style='font-size:0.75rem; font-weight:700; color:#93c5fd; "
                f"letter-spacing:1px; margin-bottom:8px;'>한자 漢字</div>"
                f"<div style='font-size:4rem; font-weight:900; color:#e0f2fe; line-height:1;'>{kanji_form}</div>"
                f"<div style='font-size:0.65rem; margin-top:8px; color:rgba(147,197,253,0.7);'>한자 표기</div>"
                f"</div>",
                unsafe_allow_html=True,
            )
        with col_arrow:
            st.markdown(
                "<div style='text-align:center; padding-top:45px; font-size:1.8rem; "
                "color:rgba(255,255,255,0.5);'>⇔</div>",
                unsafe_allow_html=True,
            )
        with col_h:
            st.markdown(
                f"<div class='word-card' style='text-align:center; border-color:rgba(251,191,36,0.5);'>"
                f"<div style='font-size:0.75rem; font-weight:700; color:#fbbf24; "
                f"letter-spacing:1px; margin-bottom:8px;'>히라가나 ひらがな</div>"
                f"<div style='font-size:4rem; font-weight:900; color:#fef3c7; line-height:1;'>{reading_form}</div>"
                f"<div style='font-size:0.65rem; margin-top:8px; color:rgba(251,191,36,0.7);'>읽기 (よみかた)</div>"
                f"</div>",
                unsafe_allow_html=True,
            )

    # ── 한자/가나 설명 ──────────────────────────────────────────────────────────
    pitch_type = word.get("pitch_accent", 0)
    pitch_name = PITCH_TYPE_NAMES.get(min(pitch_type, 3), f"{pitch_type}형")
    if is_kana_only:
        st.success("✅ 이 단어는 히라가나 또는 카타카나로만 표기합니다.")
    else:
        st.info(
            f"📖 **한자 표기**: {kanji_form} — 일상적으로 한자와 히라가나를 함께 사용합니다.  \n"
            f"**읽기**: {reading_form} ({romaji})  \n"
            f"**피치 악센트**: {pitch_name}"
        )

    # ── 뜻 보기 ────────────────────────────────────────────────────────────────
    show_key = f"show_def_{idx}"
    if show_key not in st.session_state:
        st.session_state[show_key] = False

    if not st.session_state[show_key]:
        if st.button("💡 뜻 보기", use_container_width=True):
            st.session_state[show_key] = True
            st.rerun()
    else:
        meaning = " / ".join(defs) if defs else ""
        st.markdown(
            f"<div style='text-align:center; padding:14px; font-size:1.3rem; font-weight:700; "
            f"color:#fde68a; background:rgba(255,255,255,0.12); border-radius:14px; "
            f"border:1px solid rgba(255,255,255,0.2); margin:4px 0;'>{meaning}</div>",
            unsafe_allow_html=True,
        )

    # ── TTS 발음 ────────────────────────────────────────────────────────────────
    tts_key = f"tts_bytes_{idx}"
    col_tts_btn, col_tts_player = st.columns([1, 3])
    with col_tts_btn:
        if st.button("🔊 발음 듣기", key=f"tts_btn_{idx}", use_container_width=True):
            try:
                tts_data = get("speech").tts_bytes(kanji_form)
                if tts_data:
                    st.session_state[tts_key] = tts_data
                else:
                    st.warning(f"TTS 오류 — 읽기: {reading_form}")
            except Exception as e:
                st.error(f"TTS 예외: {e}")
    with col_tts_player:
        if tts_key in st.session_state:
            st.audio(st.session_state[tts_key], format="audio/mp3")

    # ── 외웠어요 / 레슨 중단 ──────────────────────────────────────────────────
    st.markdown("")
    c_check, c_end = st.columns([3, 1])
    with c_check:
        if not is_learned:
            if st.button("✅ 외웠어요! (다음으로)", use_container_width=True, type="primary"):
                st.session_state.lesson_learned[idx] = True
                get("tracker").update_word_mastery(word, True)
                xp_result = get("gamification").award_xp("word_learned")
                if xp_result.get("leveled_up"):
                    st.balloons()
                    st.success(f"🎉 레벨업! Lv.{xp_result['level']}")
                else:
                    st.toast(f"+{xp_result['xp_gained']} XP")
                st.session_state.pop(f"tts_bytes_{idx}", None)
                st.session_state.pop(f"show_def_{idx}", None)
                st.session_state.lesson_idx = min(idx + 1, total)
                st.rerun()
        else:
            st.success("✅ 이 단어는 외웠어요!")
    with c_end:
        if st.button("🏁 중단", use_container_width=True, help="레슨 중단 및 저장"):
            get("tracker").end_session(
                st.session_state.lesson_session_id, learned_count, None
            )
            for j in range(total):
                st.session_state.pop(f"show_def_{j}", None)
                st.session_state.pop(f"tts_bytes_{j}", None)
            for k in ["lesson_words", "lesson_session_id", "lesson_learned", "lesson_idx"]:
                st.session_state.pop(k, None)
            st.rerun()


# ─── 발음 연습 ─────────────────────────────────────────────────────────────────
def show_pronunciation():
    st.header("🎙️ 발음 연습")

    parser = get("parser")
    vocab = get("vocabulary")

    # ── Section A: 피치 악센트 소개 ───────────────────────────────────────────
    st.subheader("A. 피치 악센트 소개")
    st.markdown(
        "일본어는 **피치 악센트(ピッチアクセント) 언어**입니다. "
        "같은 발음이라도 음의 높낮이 패턴에 따라 의미가 달라질 수 있습니다."
    )

    chart_png = render_all_tones_chart()
    if chart_png:
        st.image(chart_png, use_container_width=True)
    else:
        st.info("matplotlib가 설치되어 있지 않아 다이어그램을 표시할 수 없습니다.")

    st.markdown("#### 4가지 피치 악센트 타입")
    pitch_table = """
| 타입 | 이름 | 패턴 (4모라 예시) | 설명 |
|------|------|-----------|------|
| 0형 | 平板型 (へいばん) | L H H H | 첫 모라 낮고 이후 높게 유지 |
| 1형 | 頭高型 (あたまだか) | H L L L | 첫 모라 높고 즉시 낮아짐 |
| 2형 | 中高型 (なかだか) | L H L L | 두 번째 모라 높고 이후 낮아짐 |
| N형 | 尾高型 (おだか) | L H H H | 平板型과 같으나 조사 앞에서 낮아짐 |
"""
    st.markdown(pitch_table)

    # 대표 예시 단어들
    st.markdown("#### 대표 예시: 피치 악센트 비교")
    pitch_examples = [
        ("日本語", "にほんご", "0형", "일본어", 0),
        ("先生", "せんせい", "3형", "선생님", 3),
        ("天気", "てんき", "1형", "날씨", 1),
        ("友達", "ともだち", "0형", "친구", 0),
        ("今日", "きょう", "1형", "오늘", 1),
    ]
    cols = st.columns(5)
    for col, (kanji, reading, type_label, meaning, ptype) in zip(cols, pitch_examples):
        with col:
            st.markdown(
                f"<div style='text-align:center;'>"
                f"<div style='font-size:1.8rem; font-weight:900;'>{kanji}</div>"
                f"<div style='font-size:0.85rem; color:#fde68a;'>{reading}</div>"
                f"<div style='font-size:0.75rem; opacity:0.7;'>{type_label}</div>"
                f"<div style='font-size:0.75rem;'>{meaning}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )
            ex_tts_key = f"ex_tts_data_{kanji}"
            if st.button(f"🔊 {kanji}", key=f"ex_tts_{kanji}", use_container_width=True):
                tts_data = get("speech").tts_bytes(kanji)
                if tts_data:
                    st.session_state[ex_tts_key] = tts_data
            if ex_tts_key in st.session_state:
                st.audio(st.session_state[ex_tts_key], format="audio/mp3")

    st.markdown("---")

    # ── Section B: 단어 피치 악센트 탐색 ─────────────────────────────────────
    st.subheader("B. 단어 피치 악센트 탐색")

    word_options = [f"{w['simplified']} ({w.get('traditional', '')})" for w in vocab]
    selected_idx = st.selectbox(
        "단어를 선택하세요",
        range(len(word_options)),
        format_func=lambda i: word_options[i],
        key="pron_word_select",
    )

    if selected_idx is not None:
        word = vocab[selected_idx]
        kanji = word["simplified"]
        syllables = parser.get_reading_with_pitch(kanji)
        pitch_pattern = parser.get_pitch_pattern(word)

        # 단어 표시 + 모라별 피치 배지
        badge_html = " ".join(
            f"{syl['syllable']} {tone_indicator_html(syl['tone_number'])}"
            for syl in syllables
        )
        pitch_type = word.get("pitch_accent", 0)
        pitch_name = PITCH_TYPE_NAMES.get(min(pitch_type, 3), f"{pitch_type}형")
        st.markdown(
            f"<div style='text-align:center; margin:16px 0;'>"
            f"<div style='font-size:3.5rem; font-weight:900;'>{kanji}</div>"
            f"<div style='font-size:1.1rem; margin-top:8px;'>{badge_html}</div>"
            f"<div style='font-size:0.85rem; color:#fde68a; margin-top:4px;'>"
            f"{word.get('traditional', '')} / {word.get('pinyin', '')} — {pitch_name}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

        diagram_png = render_word_tone_diagram(syllables)
        if diagram_png:
            st.image(diagram_png, use_container_width=True)

        pron_tts_key = "pron_tts_word_data"
        if st.button("🔊 발음 듣기", key="pron_tts_word", use_container_width=True):
            tts_data = get("speech").tts_bytes(kanji)
            if tts_data:
                st.session_state[pron_tts_key] = tts_data
        if pron_tts_key in st.session_state:
            st.audio(st.session_state[pron_tts_key], format="audio/mp3")

        defs = word.get("definitions", [])
        if defs:
            st.markdown(f"**뜻:** {' / '.join(defs)}")

    st.markdown("---")

    # ── Section C: 피치 악센트 퀴즈 ──────────────────────────────────────────
    st.subheader("C. 피치 악센트 퀴즈")
    st.caption("단어를 보고 각 모라의 피치(H/L)를 맞추세요!")

    if "tone_quiz" not in st.session_state:
        if st.button("🎯 피치 악센트 퀴즈 시작", type="primary", use_container_width=True):
            import random
            quiz_words = random.sample(vocab, min(5, len(vocab)))
            questions = []
            for w in quiz_words:
                pattern = parser.get_pitch_pattern(w)
                if pattern:
                    questions.append({
                        "word": w["simplified"],
                        "reading": w.get("traditional", w["simplified"]),
                        "pinyin": w.get("pinyin", ""),
                        "tones": pattern,  # list of 1(L)/2(H)
                    })
            st.session_state.tone_quiz = questions
            st.rerun()
    else:
        questions = st.session_state.tone_quiz

        with st.form("tone_quiz_form"):
            user_answers = {}
            for i, q in enumerate(questions):
                hl_correct = " ".join("H" if p == 2 else "L" for p in q["tones"])
                st.markdown(
                    f"**Q{i+1}.** 다음 단어의 각 모라 피치를 H/L로 입력하세요: "
                    f"<span style='font-size:1.8rem; font-weight:700;'>{q['word']}</span> "
                    f"<span style='font-size:0.9rem; color:#fde68a;'>({q['reading']})</span>",
                    unsafe_allow_html=True,
                )
                st.caption(f"모라 수: {len(q['tones'])}개  |  H 또는 L을 공백으로 구분 (예: L H H)")
                user_answers[i] = st.text_input(
                    f"피치 패턴 (예: L H H)", key=f"tq_{i}",
                    label_visibility="collapsed",
                )

            submitted = st.form_submit_button("✅ 채점하기", type="primary")

        if submitted:
            correct = 0
            total_q = len(questions)
            for i, q in enumerate(questions):
                answer_str = user_answers.get(i, "").strip().upper()
                parts = answer_str.split()
                user_pattern = []
                for p in parts:
                    if p == "H":
                        user_pattern.append(2)
                    elif p == "L":
                        user_pattern.append(1)

                if user_pattern == q["tones"]:
                    correct += 1
                    badge_html = " ".join(tone_indicator_html(t) for t in q["tones"])
                    st.success(f"Q{i+1} ✓ {q['word']} ({q['reading']}) — {badge_html}", icon="✅")
                else:
                    expected = " ".join("H" if t == 2 else "L" for t in q["tones"])
                    badge_html = " ".join(tone_indicator_html(t) for t in q["tones"])
                    st.markdown(
                        f"Q{i+1} ✗ {q['word']} ({q['reading']}) — 정답: {expected} {badge_html}",
                        unsafe_allow_html=True,
                    )

            pct = correct / total_q * 100 if total_q > 0 else 0
            st.markdown(f"### 결과: {correct}/{total_q} ({pct:.0f}%)")
            if pct >= 80:
                st.success("🎉 훌륭해요!")
                get("gamification").award_xp("quiz_correct")
            elif pct >= 50:
                st.warning("💪 조금 더 연습하면 완벽해요!")

            if st.button("🔄 다시 도전"):
                del st.session_state["tone_quiz"]
                st.rerun()


# ─── SRS 복습 ─────────────────────────────────────────────────────────────────
def show_srs_review():
    st.header("🔄 간격 반복 복습 (SM-2)")
    st.caption("과학적 간격 반복으로 최적 시점에 복습합니다.")

    due_cards = get("srs").get_due_cards(20)

    if not due_cards:
        st.success("🎉 오늘 복습할 단어가 없습니다! 내일 다시 확인해보세요.")
        srs_stats = get("srs").get_statistics()
        c1, c2 = st.columns(2)
        with c1:
            st.metric("전체 단어", srs_stats["total_words"])
        with c2:
            st.metric("마스터 완료", srs_stats["mastered"])
        return

    st.info(f"📋 오늘 복습할 단어: **{len(due_cards)}개**")

    if "srs_idx" not in st.session_state:
        st.session_state.srs_idx = 0
        st.session_state.srs_correct = 0
        st.session_state.srs_total = 0
        st.session_state.srs_show_answer = False

    idx = st.session_state.srs_idx
    if idx >= len(due_cards):
        st.success(f"🎉 복습 완료! {st.session_state.srs_correct}/{st.session_state.srs_total} 정답")
        get("gamification").award_xp("daily_goal_met")
        if st.button("복습 다시 시작"):
            for k in ["srs_idx", "srs_correct", "srs_total", "srs_show_answer"]:
                del st.session_state[k]
            st.rerun()
        return

    card = due_cards[idx]
    total = len(due_cards)

    st.progress((idx) / total, text=f"{idx+1}/{total}")

    # 단어 카드 (한자 + 히라가나 읽기)
    reading = card.get('traditional', card.get('simplified', ''))
    st.markdown(f"""
<div class="word-card" style="max-width:400px; margin:auto;">
  <div class="japanese">{card['simplified']}</div>
  <div class="reading">{reading}</div>
</div>""", unsafe_allow_html=True)

    if not st.session_state.srs_show_answer:
        if st.button("💡 정답 보기", use_container_width=True):
            st.session_state.srs_show_answer = True
            st.rerun()
    else:
        defs = card.get("definitions", [])
        st.markdown(f"### 의미: {' / '.join(defs)}")
        st.markdown("**얼마나 기억했나요?**")

        cols = st.columns(4)
        quality_labels = [
            ("😫 완전 까먹음", 0, "red"),
            ("😕 어렵게 기억", 2, "orange"),
            ("🙂 약간 망설임", 4, "blue"),
            ("😄 완벽!", 5, "green"),
        ]
        for col, (label, quality, _) in zip(cols, quality_labels):
            with col:
                if st.button(label, use_container_width=True):
                    get("srs").process_review(card["simplified"], quality)
                    if quality >= 3:
                        st.session_state.srs_correct += 1
                        get("gamification").award_xp("quiz_correct")
                    st.session_state.srs_total += 1
                    st.session_state.srs_idx += 1
                    st.session_state.srs_show_answer = False
                    st.rerun()


# ─── AI 회화 ──────────────────────────────────────────────────────────────────
def show_conversation():
    st.header("💬 AI 회화 연습")
    st.caption("AI 튜터와 일본어로 대화하며 실력을 키우세요!")

    tutor = get("ai_tutor")

    if not tutor.has_api:
        with st.expander("⚙️ Claude API 키 설정 (선택 — 없어도 기본 대화 가능)", expanded=True):
            st.markdown("API 키를 설정하면 **진짜 AI 선생님**과 자유로운 대화가 가능합니다.")
            api_input = st.text_input(
                "ANTHROPIC_API_KEY",
                type="password",
                placeholder="sk-ant-...",
                key="api_key_input",
            )
            if st.button("🔑 API 키 적용"):
                if api_input.startswith("sk-ant-"):
                    import anthropic as _anth
                    try:
                        tutor.client = _anth.Anthropic(api_key=api_input)
                        tutor.client.messages.create(
                            model="claude-haiku-4-5-20251001",
                            max_tokens=5,
                            messages=[{"role": "user", "content": "hi"}],
                        )
                        st.success("✅ API 키 확인 완료! 이제 실제 AI와 대화합니다.")
                        st.rerun()
                    except Exception as e:
                        tutor.client = None
                        st.error(f"❌ 키 오류: {e}")
                else:
                    st.warning("올바른 Anthropic API 키 형식이 아닙니다 (sk-ant-로 시작해야 합니다).")
        st.info("🤖 **기본 대화 모드** — 주요 패턴(인사·날씨·음식 등)으로 연습 중입니다. "
                "API 키 없이도 자유롭게 입력해보세요!")
    else:
        st.success("🟢 Claude AI 연결됨 — 실시간 AI 선생님과 대화 중!")

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
        st.session_state.chat_corrections = []
        st.session_state.chat_session_id = get("tracker").start_session(0, "conversation")
        st.session_state.chat_turn = 0

    voice_mode = st.toggle("🎤 음성 모드", value=False, key="voice_mode_toggle",
                           help="켜면 AI 응답을 자동 재생하고, 마이크로 입력할 수 있습니다.")

    for i, msg in enumerate(st.session_state.chat_history):
        with st.chat_message(msg["role"]):
            st.write(msg["content"])
            if msg["role"] == "assistant":
                ai_text_for_tts = msg["content"].split("\n")[0]
                is_latest = (i == len(st.session_state.chat_history) - 1)
                chat_tts_key = f"chat_tts_data_{i}"
                tts_col, _ = st.columns([1, 5])
                with tts_col:
                    if st.button("🔊", key=f"tts_btn_{i}", help="음성 재생"):
                        tts_data = get("speech").tts_bytes(ai_text_for_tts)
                        if tts_data:
                            st.session_state[chat_tts_key] = tts_data
                        else:
                            st.caption("TTS를 사용할 수 없습니다.")
                if chat_tts_key in st.session_state:
                    st.audio(st.session_state[chat_tts_key], format='audio/mp3')
                if voice_mode and is_latest and st.session_state.get("play_tts_latest", False):
                    tts_data = get("speech").tts_bytes(ai_text_for_tts)
                    if tts_data:
                        st.audio(tts_data, format='audio/mp3', autoplay=True)
                    st.session_state.play_tts_latest = False

                if i < len(st.session_state.chat_corrections):
                    correction = st.session_state.chat_corrections[i // 2]
                    if correction.get("corrections"):
                        with st.expander("📝 교정 사항"):
                            for c in correction["corrections"]:
                                st.markdown(f"""
<div class="correction-box">
  ❌ <b>원문:</b> {c.get('original', '')} → ✅ <b>교정:</b> {c.get('corrected', '')}<br>
  💡 {c.get('explanation', '')}
</div>""", unsafe_allow_html=True)
                    if correction.get("suggestions"):
                        for s in correction["suggestions"]:
                            st.markdown(f'<div class="suggestion-box">💡 {s}</div>', unsafe_allow_html=True)

    # ── 음성 입력 ────────────────────────────────────────────────────────────
    if voice_mode:
        st.markdown("---")
        v_col, info_col = st.columns([1, 2])
        with v_col:
            try:
                audio_value = st.audio_input("🎙️ 녹음하려면 클릭", key="voice_rec")
                if audio_value is not None:
                    raw_bytes = audio_value.read()
                    with st.spinner("🎙️ 음성 인식 중..."):
                        stt_result = get("speech").stt_from_bytes(raw_bytes, language="ja-JP")
                    if stt_result:
                        st.session_state.voice_transcribed = stt_result
                    elif stt_result == "":
                        st.warning("음성을 인식하지 못했습니다. 다시 시도해주세요.")
                    else:
                        st.error("음성 인식에 실패했습니다.")
            except Exception as e:
                st.caption(f"음성 입력 불가: {e}")

        with info_col:
            if "voice_transcribed" in st.session_state:
                vtxt = st.session_state.voice_transcribed
                st.info(f"🎙️ 인식 결과: **{vtxt}**")
                if st.button("📤 전송하기", key="send_voice_btn", type="primary"):
                    st.session_state.pending_voice_input = vtxt
                    del st.session_state.voice_transcribed
                    st.rerun()
            else:
                st.caption("일본어로 말하면 자동으로 텍스트로 변환됩니다.")

    user_input = st.chat_input("일본어 또는 한국어로 입력하세요...")

    if not user_input and "pending_voice_input" in st.session_state:
        user_input = st.session_state.pop("pending_voice_input")

    if user_input:
        st.session_state.chat_history.append({"role": "user", "content": user_input})

        with st.spinner("AI 튜터가 응답 중..."):
            response = get("ai_tutor").chat_practice(user_input)

        ai_text = response.get("response", "いいですね！頑張ってください！")
        romaji = response.get("response_pinyin", "")
        translation = response.get("response_translation", "")

        display = ai_text
        if romaji:
            display += f"\n*{romaji}*"
        if translation:
            display += f"\n**{translation}**"

        st.session_state.chat_history.append({"role": "assistant", "content": display})
        st.session_state.chat_corrections.append(response)
        st.session_state.play_tts_latest = True

        st.session_state.chat_turn += 1
        get("tracker").save_conversation_turn(
            st.session_state.chat_session_id,
            st.session_state.chat_turn,
            user_input, ai_text,
            str(response.get("corrections", [])),
            str(response.get("suggestions", [])),
        )
        get("gamification").award_xp("conversation_turn")
        st.rerun()

    col1, col2 = st.columns(2)
    with col1:
        if st.button("🗑️ 대화 초기화"):
            for k in ["chat_history", "chat_corrections", "chat_session_id", "chat_turn"]:
                if k in st.session_state:
                    del st.session_state[k]
            get("ai_tutor").conversation_history = []
            st.rerun()
    with col2:
        if st.button("📖 문법 설명 요청"):
            if st.session_state.chat_history:
                last_user = next(
                    (m["content"] for m in reversed(st.session_state.chat_history) if m["role"] == "user"),
                    None
                )
                if last_user:
                    with st.spinner("문법 설명 생성 중..."):
                        explanation = get("orchestrator").tutor_agent.explain_grammar(last_user)
                    st.info(explanation.get("structure", ""))
                    for gp in explanation.get("grammar_points", []):
                        st.markdown(f"- **{gp.get('point', '')}**: {gp.get('explanation', '')}")


# ─── 퀴즈 ─────────────────────────────────────────────────────────────────────
def show_quiz():
    st.header("📝 퀴즈")

    vocab = get("vocabulary")
    stats = _cached_statistics()

    if "quiz_data" not in st.session_state:
        c1, c2, c3 = st.columns(3)
        with c1:
            count = st.slider("문제 수", 10, 200, 100)
        with c2:
            lesson_start = st.slider("레슨 시작", 0, max(0, len(vocab) // 10 - 1), 0)
        with c3:
            st.write("")

        if st.button("🎯 퀴즈 시작", type="primary"):
            word_slice = vocab[lesson_start * 10: lesson_start * 10 + 500]
            if not word_slice:
                word_slice = vocab
            recent_scores = [stats.get("average_quiz_score", 70)] * 3

            questions = get("eval_agent").generate_adaptive_quiz(word_slice, recent_scores, count)
            session_id = get("tracker").start_session(lesson_start, "quiz")
            st.session_state.quiz_data = questions
            st.session_state.quiz_answers = {}
            st.session_state.quiz_session_id = session_id
            st.rerun()
        return

    questions = st.session_state.quiz_data
    st.info(f"총 {len(questions)}문제")

    with st.form("quiz_form"):
        for i, q in enumerate(questions):
            st.markdown(f"**Q{i+1}.** {q['question']}")
            q_type = q.get("type", "translation")

            if q_type == "fill_blank":
                answer = st.text_input(f"답 입력 #{i+1}", key=f"q_{i}", label_visibility="collapsed")
            else:
                options = q.get("options", [])
                if options:
                    answer = st.radio(f"선택 #{i+1}", options, key=f"q_{i}", index=None, label_visibility="collapsed")
                else:
                    answer = st.text_input(f"답 입력 #{i+1}", key=f"q_{i}", label_visibility="collapsed")

            st.session_state.quiz_answers[i] = answer
            st.markdown("---")

        submitted = st.form_submit_button("✅ 채점하기", type="primary")

    if submitted:
        score = 0
        total_points = 0
        results = []

        for i, q in enumerate(questions):
            user_answer = st.session_state.quiz_answers.get(i, "")
            eval_result = get("eval_agent").evaluate_answer(q, user_answer)
            results.append(eval_result)
            score += eval_result["score"]
            total_points += q.get("points", 5)

        percentage = (score / total_points * 100) if total_points > 0 else 0

        if percentage >= 100:
            st.balloons()
        get("tracker").end_session(
            st.session_state.quiz_session_id, 0, percentage
        )
        xp_gained = get("gamification").award_xp("quiz_correct", extra_multiplier=percentage / 100)
        if percentage >= 100:
            get("gamification").award_xp("quiz_perfect")

        st.markdown(f"## 결과: {score}/{total_points}점 ({percentage:.1f}%)")
        if percentage >= 80:
            st.success("🎉 훌륭해요!")
        elif percentage >= 60:
            st.warning("💪 조금 더 연습해봐요!")
        else:
            st.error("📚 단어를 더 복습해보세요!")

        st.info(f"+{xp_gained['xp_gained']} XP 획득!")

        for i, (q, r) in enumerate(zip(questions, results)):
            if r["is_correct"]:
                st.success(f"Q{i+1} ✓ {r['feedback']}")
            else:
                st.error(f"Q{i+1} ✗ {r['feedback']}")
            if r.get("explanation"):
                st.caption(r["explanation"])

        if st.button("🔄 새 퀴즈"):
            for k in ["quiz_data", "quiz_answers", "quiz_session_id"]:
                if k in st.session_state:
                    del st.session_state[k]
            st.rerun()


# ─── 진도 확인 ─────────────────────────────────────────────────────────────────
def show_progress():
    st.header("📊 학습 진도")

    stats = _cached_statistics()
    level_info = _cached_level_info()

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("레벨", f"Lv.{level_info['level']}")
    with c2:
        st.metric("총 XP", f"{level_info['total_xp']}")
    with c3:
        st.metric("학습 시간", f"{stats['total_study_hours']:.1f}시간")
    with c4:
        st.metric("마스터 단어", f"{stats['mastered_words']}개")

    st.markdown(f"**다음 레벨까지**: {level_info['current_in_level']} / {level_info['xp_for_next_level']} XP")
    st.progress(level_info["progress_percent"] / 100)

    st.markdown("---")

    col_chart, col_review = st.columns([2, 1])

    with col_chart:
        curve = _cached_learning_curve(30)
        if curve:
            df = pd.DataFrame(curve, columns=["날짜", "세션수", "평균점수"])
            df["평균점수"] = df["평균점수"].fillna(0)
            fig = px.bar(df, x="날짜", y="세션수", title="30일 학습 세션",
                         color_discrete_sequence=["#764ba2"])
            fig.update_layout(height=280, margin=dict(l=0, r=0, t=30, b=0))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("아직 데이터가 없습니다. 학습을 시작해보세요!")

    with col_review:
        st.subheader("복습 대기 단어")
        review_words = get("tracker").get_words_for_review(8)
        if review_words:
            for w in review_words:
                st.markdown(f"- **{w[0]}** ({w[2]}) — *{w[1]}*")
        else:
            st.success("복습할 단어가 없습니다! 🎉")

    st.markdown("---")
    st.subheader("💡 학습 인사이트")
    data_agent = get("orchestrator").data_agent
    if data_agent:
        analysis = data_agent.analyze_progress()
        for insight in analysis.get("insights", []):
            st.info(insight)
        st.subheader("📋 추천 사항")
        for rec in analysis.get("recommendations", []):
            st.markdown(f"- {rec}")


# ─── 업적 ─────────────────────────────────────────────────────────────────────
def show_achievements():
    st.header("🏆 업적")

    achievements = get("gamification").get_all_achievements()

    if not achievements:
        st.info("아직 업적이 없습니다. 학습을 시작하면 업적을 달성할 수 있어요!")
        return

    categories = {"words": "📖 단어", "streak": "🔥 연속", "score": "🎯 점수",
                  "time": "⏱️ 시간", "special": "⭐ 특별"}

    for cat_key, cat_name in categories.items():
        cat_achievements = [a for a in achievements if a.get("category") == cat_key]
        if not cat_achievements:
            continue

        st.subheader(cat_name)
        cols = st.columns(min(4, len(cat_achievements)))
        for i, ach in enumerate(cat_achievements):
            with cols[i % len(cols)]:
                css_class = "badge-unlocked" if ach["unlocked"] else "badge-locked"
                icon = ach.get("icon", "🏅")
                st.markdown(f"""
<div class="{css_class}" style="text-align:center; width:100%;">
  <div style="font-size:2rem;">{icon}</div>
  <b>{ach['name']}</b><br>
  <small>{ach['description']}</small>
  {'<br><small>✅ 달성!</small>' if ach['unlocked'] else ''}
</div>""", unsafe_allow_html=True)

    unlocked = sum(1 for a in achievements if a["unlocked"])
    st.markdown("---")
    st.metric("달성한 업적", f"{unlocked} / {len(achievements)}")
    st.progress(unlocked / len(achievements) if achievements else 0)


# ─── 메인 ─────────────────────────────────────────────────────────────────────
def main():
    menu = render_sidebar()

    if menu == "🏠 홈":
        show_home()
    elif menu == "📚 단어 학습":
        show_vocabulary_lesson()
    elif menu == "🎙️ 발음 연습":
        show_pronunciation()
    elif menu == "🔄 간격 복습 (SRS)":
        show_srs_review()
    elif menu == "💬 AI 회화":
        show_conversation()
    elif menu == "📝 퀴즈":
        show_quiz()
    elif menu == "📊 진도 확인":
        show_progress()
    elif menu == "🏆 업적":
        show_achievements()


if __name__ == "__main__":
    main()
