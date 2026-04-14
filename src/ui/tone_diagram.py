"""
피치 악센트 다이어그램 시각화 모듈
matplotlib 기반 일본어 피치 악센트 곡선 렌더링
"""

import io
from typing import List, Dict

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.font_manager as fm
    import numpy as np
    HAS_MPL = True
    # 한글 + 일본어 폰트 설정 (macOS 우선)
    _KR_FONTS = ["Apple SD Gothic Neo", "AppleGothic", "Nanum Gothic",
                 "Malgun Gothic", "NanumGothic", "sans-serif"]
    for _fname in _KR_FONTS:
        if any(_fname == f.name for f in fm.fontManager.ttflist):
            matplotlib.rcParams["font.family"] = _fname
            break
    matplotlib.rcParams["axes.unicode_minus"] = False
except ImportError:
    HAS_MPL = False

# 피치 타입별 색상
# tone_number 1=L(저), 2=H(고)
TONE_COLORS = {
    1: "#3B82F6",   # 파랑 (低 L)
    2: "#EF4444",   # 빨강 (高 H)
    # 피치 악센트 타입별 개요 색상
    10: "#EF4444",  # 0형 (平板型) — 빨강
    11: "#22C55E",  # 1형 (頭高型) — 초록
    12: "#F59E0B",  # 2형 (中高型) — 노랑
    13: "#A855F7",  # N형 (尾高型) — 보라
}

TONE_NAMES_KR = {
    1: "L (低)",
    2: "H (高)",
}

# 피치 악센트 타입별 개요 이름
PITCH_TYPE_NAMES = {
    0: "0형 平板型 (へいばん)",
    1: "1형 頭高型 (あたまだか)",
    2: "2형 中高型 (なかだか)",
    3: "N형 尾高型 (おだか)",
}

# 피치 악센트 타입별 대표 곡선 (4모라 기준, y: 1=L, 2=H)
# x: [0, 1, 2, 3] 모라 위치
_PITCH_TYPE_CURVES = {
    0: ([0, 1, 2, 3], [1, 2, 2, 2]),   # 平板型: L H H H
    1: ([0, 1, 2, 3], [2, 1, 1, 1]),   # 頭高型: H L L L
    2: ([0, 1, 2, 3], [1, 2, 1, 1]),   # 中高型2: L H L L
    3: ([0, 1, 2, 3], [1, 2, 2, 2]),   # 尾高型: L H H H (視覚上0と同じ、助詞前で下がる)
}


_all_tones_cache: bytes = b""


def render_all_tones_chart() -> bytes:
    """
    일본어 피치 악센트 4가지 패턴 개요 차트를 PNG 바이트로 반환.
    결과를 모듈 레벨에서 캐시하여 한 번만 렌더링합니다.
    """
    global _all_tones_cache
    if _all_tones_cache:
        return _all_tones_cache
    if not HAS_MPL:
        return b""

    fig, ax = plt.subplots(figsize=(8, 4), facecolor="none")
    ax.set_facecolor("none")

    colors = ["#EF4444", "#22C55E", "#F59E0B", "#A855F7"]
    for idx, (ptype, label) in enumerate(PITCH_TYPE_NAMES.items()):
        xs, ys = _PITCH_TYPE_CURVES[ptype]
        # 계단형 곡선 (step)
        xs_step = []
        ys_step = []
        for i in range(len(xs) - 1):
            xs_step += [xs[i], xs[i + 1]]
            ys_step += [ys[i], ys[i]]
        xs_step.append(xs[-1])
        ys_step.append(ys[-1])
        # 약간 오프셋으로 겹침 방지
        y_arr = np.array(ys_step, dtype=float) + idx * 0.05
        ax.plot(xs_step, y_arr, color=colors[idx], linewidth=2.5,
                label=label, solid_capstyle="round")
        # 모라 위치에 점
        ax.scatter(xs, ys, color=colors[idx], s=60, zorder=5)

    ax.set_ylim(0.5, 2.8)
    ax.set_xlim(-0.3, 3.5)
    ax.set_ylabel("Pitch", color="white", fontsize=11)
    ax.set_xlabel("Mora", color="white", fontsize=11)
    ax.set_title("Japanese Pitch Accent Patterns", color="white", fontsize=14, fontweight="bold")
    ax.set_yticks([1, 2])
    ax.set_yticklabels(["L (低)", "H (高)"], color="white", fontsize=10)
    ax.set_xticks([0, 1, 2, 3])
    ax.set_xticklabels(["モ1", "モ2", "モ3", "モ4"], color="white", fontsize=9)
    ax.tick_params(colors="white")
    for spine in ax.spines.values():
        spine.set_color((1, 1, 1, 0.3))
    ax.legend(loc="upper right", fontsize=8, framealpha=0.3,
              labelcolor="white", facecolor="none", edgecolor=(1, 1, 1, 0.3))

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, transparent=True, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    _all_tones_cache = buf.getvalue()
    return _all_tones_cache


_word_tone_cache: dict = {}


def render_word_tone_diagram(syllables: List[Dict]) -> bytes:
    """
    단어별 피치 악센트 계단형 PNG.

    Args:
        syllables: [{"syllable": "に", "tone_number": 1, "tone3": "ni"}, ...]
                   tone_number: 1=L, 2=H

    Returns:
        PNG 바이트
    """
    if not HAS_MPL or not syllables:
        return b""

    cache_key = tuple((s["syllable"], s["tone_number"]) for s in syllables)
    if cache_key in _word_tone_cache:
        return _word_tone_cache[cache_key]

    n = len(syllables)
    fig, ax = plt.subplots(figsize=(max(3, n * 1.8), 3), facecolor="none")
    ax.set_facecolor("none")

    xs = list(range(n))
    ys = [s["tone_number"] for s in syllables]  # 1=L or 2=H

    # 계단형 곡선
    xs_step = []
    ys_step = []
    for i in range(n - 1):
        xs_step += [xs[i], xs[i + 1]]
        ys_step += [ys[i], ys[i]]
    xs_step.append(xs[-1])
    ys_step.append(ys[-1])

    ax.plot(xs_step, ys_step, color="#EF4444", linewidth=4, solid_capstyle="round")
    # 각 모라에 점 + 레이블
    for i, syl in enumerate(syllables):
        pitch = syl["tone_number"]
        color = TONE_COLORS.get(pitch, "#9CA3AF")
        ax.scatter([i], [pitch], color=color, s=100, zorder=5)
        # 모라 텍스트 (히라가나)
        ax.text(i, -0.25, syl["syllable"],
                ha="center", va="top", fontsize=13, color="white", fontweight="bold")

    ax.set_ylim(0.5, 2.5)
    ax.set_xlim(-0.5, n - 0.5)
    ax.set_yticks([1, 2])
    ax.set_yticklabels(["L (低)", "H (高)"], color="white", fontsize=10)
    ax.set_xticks([])
    ax.tick_params(colors="white")
    for spine in ax.spines.values():
        spine.set_color((1, 1, 1, 0.3))

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, transparent=True, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    result = buf.getvalue()
    _word_tone_cache[cache_key] = result
    return result


def tone_indicator_html(tone_number: int) -> str:
    """
    피치 값(1=L, 2=H)에 대한 인라인 컬러 배지 HTML.

    Args:
        tone_number: 1 (L 저음) 또는 2 (H 고음)

    Returns:
        HTML 문자열 (인라인 배지)
    """
    if tone_number == 2:
        color = "#EF4444"
        label = "H"
    else:
        color = "#3B82F6"
        label = "L"
    return (
        f'<span style="display:inline-block; background:{color}; color:#fff; '
        f'font-size:0.65rem; font-weight:700; width:22px; height:22px; '
        f'line-height:22px; text-align:center; border-radius:50%; '
        f'margin:0 2px; vertical-align:middle; '
        f'box-shadow:0 2px 6px rgba(0,0,0,0.25);">{label}</span>'
    )


# 하위 호환 alias
pitch_indicator_html = tone_indicator_html
