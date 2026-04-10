import math
from dataclasses import dataclass
from typing import Dict, List, Tuple

import matplotlib.pyplot as plt
import matplotlib.patches as patches
import pandas as pd
import streamlit as st


st.set_page_config(
    page_title="BoothGen AI",
    page_icon="🧩",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------- Data structures ----------
@dataclass
class Zone:
    name: str
    width: float
    height: float
    color: str
    x: float = 0.0
    y: float = 0.0

    @property
    def area(self) -> float:
        return self.width * self.height


# ---------- Default presets ----------
BRAND_PRESETS: Dict[str, Dict[str, str]] = {
    "Kia": {
        "keywords": "future mobility, sustainable, innovative, dynamic, premium",
        "colors": "#05141F, #FFFFFF, #C21B2E",
        "tone": "미래지향적이고 정제된 브랜드 경험",
    },
    "Tech Startup": {
        "keywords": "smart, efficient, minimal, digital, interactive",
        "colors": "#0B57D0, #FFFFFF, #B8C7E0",
        "tone": "디지털 인터랙션 중심의 가벼운 체험형 경험",
    },
    "Beauty Brand": {
        "keywords": "soft, immersive, warm, elegant, premium",
        "colors": "#F2D7D9, #FFFFFF, #C07A86",
        "tone": "감각적이고 체류 시간이 긴 몰입형 경험",
    },
}

ZONE_LIBRARY: Dict[str, Tuple[float, float, str]] = {
    "Entry": (2.0, 2.0, "#DDEBF7"),
    "Hero Display": (3.0, 3.0, "#FCE4D6"),
    "Product Wall": (4.0, 1.5, "#E2F0D9"),
    "Interactive Experience": (3.5, 3.0, "#FFF2CC"),
    "Consultation": (3.0, 2.5, "#E4DFEC"),
    "Storage": (2.0, 1.5, "#D9EAD3"),
    "Media Screen": (2.5, 1.0, "#D0E0E3"),
    "Photo Spot": (2.5, 2.5, "#F4CCCC"),
}

PURPOSE_PRESETS: Dict[str, List[str]] = {
    "브랜드 홍보": ["Entry", "Hero Display", "Media Screen", "Photo Spot", "Storage"],
    "체험 중심": ["Entry", "Hero Display", "Interactive Experience", "Media Screen", "Storage"],
    "상담/리드 수집": ["Entry", "Hero Display", "Consultation", "Product Wall", "Storage"],
    "판매 중심": ["Entry", "Hero Display", "Product Wall", "Consultation", "Storage"],
}


def parse_colors(color_text: str) -> List[str]:
    colors = [c.strip() for c in color_text.split(",") if c.strip()]
    if not colors:
        return ["#05141F", "#FFFFFF", "#C21B2E"]
    return colors[:5]


# ---------- Core logic ----------
def build_zones(purpose: str, scale_factor: float = 1.0) -> List[Zone]:
    zone_names = PURPOSE_PRESETS[purpose]
    zones: List[Zone] = []
    for name in zone_names:
        w, h, color = ZONE_LIBRARY[name]
        zones.append(Zone(name=name, width=w * scale_factor, height=h * scale_factor, color=color))
    return zones


def pack_zones_greedy(booth_w: float, booth_h: float, zones: List[Zone], aisle_ratio: float = 0.12) -> Tuple[List[Zone], List[Tuple[float, float, float, float]]]:
    """
    Simple shelf-packing layout for booth zoning.
    Returns placed zones and aisle rectangles.
    """
    aisle = max(0.8, min(1.5, min(booth_w, booth_h) * aisle_ratio))
    x_cursor = aisle
    y_cursor = aisle
    row_height = 0.0
    placed: List[Zone] = []

    usable_w = booth_w - aisle * 2
    usable_h = booth_h - aisle * 2

    if usable_w <= 0 or usable_h <= 0:
        return [], []

    for zone in sorted(zones, key=lambda z: z.area, reverse=True):
        if zone.width > usable_w or zone.height > usable_h:
            continue

        if x_cursor + zone.width > booth_w - aisle:
            x_cursor = aisle
            y_cursor += row_height + aisle
            row_height = 0.0

        if y_cursor + zone.height > booth_h - aisle:
            continue

        zone.x = x_cursor
        zone.y = y_cursor
        placed.append(zone)

        x_cursor += zone.width + aisle
        row_height = max(row_height, zone.height)

    # Main circulation spine: center vertical aisle + entry buffer
    aisles = [
        (booth_w * 0.45, 0.0, max(1.2, booth_w * 0.10), booth_h),
        (0.0, 0.0, booth_w, max(1.2, booth_h * 0.10)),
    ]
    return placed, aisles


def evaluate_layout(booth_w: float, booth_h: float, placed: List[Zone]) -> Dict[str, float]:
    booth_area = booth_w * booth_h
    used_area = sum(z.area for z in placed)
    utilization = used_area / booth_area if booth_area else 0.0
    return {
        "booth_area": booth_area,
        "used_area": used_area,
        "utilization": utilization,
        "zone_count": len(placed),
    }


def generate_concept_text(brand_name: str, keywords: str, purpose: str, tone: str) -> str:
    purpose_map = {
        "브랜드 홍보": "브랜드 인지와 첫인상을 강화하는 방향",
        "체험 중심": "직접 만지고 경험하며 기억에 남게 하는 방향",
        "상담/리드 수집": "대화를 유도하고 리드를 확보하는 방향",
        "판매 중심": "제품 탐색에서 상담·구매 전환까지 이어지는 방향",
    }
    return (
        f"{brand_name} 전시부스는 {keywords} 키워드를 바탕으로 {tone}을 구현합니다. "
        f"공간 구조는 {purpose_map[purpose]}으로 설계하며, 입구-히어로존-핵심 체험/상담존이 자연스럽게 연결되도록 구성합니다. "
        f"방문자는 짧은 시간 안에 브랜드 메시지를 이해하고, 핵심 제품 또는 서비스를 체험한 뒤 다음 액션으로 이어질 수 있어야 합니다."
    )


def generate_design_guidelines(brand_name: str, colors: List[str], keywords: str, purpose: str) -> List[str]:
    lines = [
        f"메인 컬러는 {colors[0]}를 중심으로 적용하고, 보조 컬러는 {', '.join(colors[1:3]) if len(colors) > 1 else colors[0]}를 사용합니다.",
        f"브랜드 키워드({keywords})가 즉시 읽히도록 히어로 디스플레이를 입구 시야축 정면에 배치합니다.",
        f"{purpose} 목적에 맞춰 체류시간이 긴 존은 부스 내부로, 빠른 주목을 끄는 존은 외곽 전면으로 배치합니다.",
        f"{brand_name}의 브랜드 경험이 단순 전시가 아니라 '이동-체험-이해-행동' 순서로 이어지도록 동선을 단순화합니다.",
    ]
    return lines


def render_layout(booth_w: float, booth_h: float, zones: List[Zone], aisles: List[Tuple[float, float, float, float]], accent_color: str):
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.add_patch(patches.Rectangle((0, 0), booth_w, booth_h, fill=False, linewidth=2))

    for x, y, w, h in aisles:
        ax.add_patch(
            patches.Rectangle((x, y), w, h, fill=True, alpha=0.15, hatch="//")
        )

    for zone in zones:
        rect = patches.Rectangle((zone.x, zone.y), zone.width, zone.height, facecolor=zone.color, edgecolor="black")
        ax.add_patch(rect)
        ax.text(zone.x + zone.width / 2, zone.y + zone.height / 2, zone.name, ha="center", va="center", fontsize=9)

    # Emphasize entry edge
    ax.plot([0, booth_w], [0, 0], linewidth=6, alpha=0.4)
    ax.set_xlim(0, booth_w)
    ax.set_ylim(0, booth_h)
    ax.set_aspect("equal")
    ax.set_title("Auto-generated Booth Zoning Layout")
    ax.set_xlabel("Width (m)")
    ax.set_ylabel("Depth (m)")
    st.pyplot(fig)


# ---------- UI ----------
st.title("🧩 BoothGen AI")
st.caption("브랜드 가이드를 입력하면 전시부스 레이아웃과 공간 콘셉트를 자동 생성하는 Streamlit 프로토타입")

with st.sidebar:
    st.header("입력 설정")
    preset = st.selectbox("브랜드 프리셋", ["Custom"] + list(BRAND_PRESETS.keys()))

    if preset != "Custom":
        brand_name = preset
        keywords = st.text_input("브랜드 키워드", BRAND_PRESETS[preset]["keywords"])
        colors_text = st.text_input("브랜드 컬러(쉼표 구분)", BRAND_PRESETS[preset]["colors"])
        tone = st.text_input("브랜드 톤", BRAND_PRESETS[preset]["tone"])
    else:
        brand_name = st.text_input("브랜드명", "My Brand")
        keywords = st.text_input("브랜드 키워드", "innovative, premium, immersive")
        colors_text = st.text_input("브랜드 컬러(쉼표 구분)", "#111111, #FFFFFF, #D72638")
        tone = st.text_input("브랜드 톤", "정제되고 몰입감 있는 브랜드 경험")

    booth_w = st.number_input("부스 가로(m)", min_value=4.0, max_value=30.0, value=8.0, step=1.0)
    booth_h = st.number_input("부스 세로(m)", min_value=4.0, max_value=30.0, value=8.0, step=1.0)
    purpose = st.selectbox("부스 목적", list(PURPOSE_PRESETS.keys()))
    scale_factor = st.slider("존 크기 배율", min_value=0.8, max_value=1.3, value=1.0, step=0.05)
    aisle_ratio = st.slider("동선 비율", min_value=0.08, max_value=0.20, value=0.12, step=0.01)

    generate = st.button("부스 생성", type="primary")

if not generate:
    st.info("왼쪽에서 브랜드와 부스 조건을 입력한 뒤 **부스 생성**을 눌러주세요.")
    st.stop()

colors = parse_colors(colors_text)
zones = build_zones(purpose=purpose, scale_factor=scale_factor)
placed_zones, aisles = pack_zones_greedy(booth_w=booth_w, booth_h=booth_h, zones=zones, aisle_ratio=aisle_ratio)
metrics = evaluate_layout(booth_w=booth_w, booth_h=booth_h, placed=placed_zones)
concept_text = generate_concept_text(brand_name, keywords, purpose, tone)
guidelines = generate_design_guidelines(brand_name, colors, keywords, purpose)

left, right = st.columns([1.15, 0.85])

with left:
    render_layout(booth_w, booth_h, placed_zones, aisles, colors[0])

with right:
    st.subheader("생성된 공간 콘셉트")
    st.write(concept_text)

    st.subheader("핵심 설계 가이드")
    for line in guidelines:
        st.write(f"- {line}")

    st.subheader("레이아웃 지표")
    m1, m2 = st.columns(2)
    m1.metric("배치 존 수", int(metrics["zone_count"]))
    m2.metric("공간 활용률", f"{metrics['utilization'] * 100:.1f}%")
    m3, m4 = st.columns(2)
    m3.metric("부스 면적", f"{metrics['booth_area']:.1f}㎡")
    m4.metric("배치 면적", f"{metrics['used_area']:.1f}㎡")

st.divider()

col1, col2 = st.columns(2)
with col1:
    st.subheader("배치 존 상세")
    if placed_zones:
        df = pd.DataFrame(
            [
                {
                    "Zone": z.name,
                    "Width(m)": round(z.width, 2),
                    "Height(m)": round(z.height, 2),
                    "Area(㎡)": round(z.area, 2),
                    "X": round(z.x, 2),
                    "Y": round(z.y, 2),
                }
                for z in placed_zones
            ]
        )
        st.dataframe(df, use_container_width=True)
    else:
        st.warning("현재 입력값으로는 배치 가능한 존이 없습니다. 부스 크기 또는 존 크기 배율을 조정해보세요.")

with col2:
    st.subheader("확장 아이디어")
    st.write(
        "1) 브랜드 가이드 PDF 업로드 후 키워드 자동 추출\n"
        "2) 이미지 생성 API 연결을 통한 3D 스타일 보드 생성\n"
        "3) 방문자 시뮬레이션을 통한 혼잡도 예측\n"
        "4) PBV 내부 공간 커스터마이징으로 확장"
    )

st.divider()
with st.expander("이 프로토타입이 보여주는 것"):
    st.write(
        "- 레이아웃 생성은 알고리즘 기반으로 처리\n"
        "- 브랜드 톤/가이드는 생성형 AI가 해석한다고 가정\n"
        "- 즉, '배치 로직'과 '스타일 생성'을 분리한 구조\n"
        "- 실제 과제 제출 시에는 이 구조를 시스템 설계 관점에서 설명하면 됩니다."
    )
