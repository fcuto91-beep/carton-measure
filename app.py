import streamlit as st
import cv2
import numpy as np

st.set_page_config(page_title="단상자 정밀 측정기", layout="centered")
st.title("📦 단상자 자동 인식 & 정밀 측정기")

# 1. 설정
marker_size_mm = st.sidebar.number_input("마커 한 변 크기 (mm)", value=40.0, step=1.0)
clearance = st.sidebar.number_input("가이드 여유 공차 (mm)", value=1.5, step=0.5)

up = st.file_uploader("📷 단상자 사진 업로드", type=["jpg", "jpeg", "png"])

if up is None:
    st.info("단상자 사진을 먼저 올려주세요.")
    st.stop()

# 이미지 디코딩
file_bytes = np.asarray(bytearray(up.read()), dtype=np.uint8)
img_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
h_orig, w_orig = img_bgr.shape[:2]
gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

# 2. ArUco 마커 자동 감지 (DICT_4X4_50)
aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
parameters = cv2.aruco.DetectorParameters()
parameters.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
detector = cv2.aruco.ArucoDetector(aruco_dict, parameters)
corners, ids, _ = detector.detectMarkers(gray)

if ids is None or len(ids) == 0:
    st.error("⚠️ 마커를 인식하지 못했습니다. 네 모서리 마커가 가려지지 않게 촬영해 주세요.")
    st.stop()

# 1px당 mm 스케일 자동 계산
perims = [cv2.arcLength(c, True) for c in corners]
orig_px_to_mm = (marker_size_mm * 4.0) / np.mean(perims)

st.success(f"✅ ArUco 마커 {len(ids)}개 자동 인식 완료! (1px = {orig_px_to_mm:.4f} mm)")

# 3. 측정 모드 선택
measure_type = st.radio("측정 기준 선택", ["↔️ 가로 폭 측정 (매거진 가이드)", "↕️ 세로 길이 측정"], horizontal=True)

st.write("---")
st.subheader("🎯 양 끝 포인트 정밀 맞추기")
st.caption("터치 드래그 오차 없이, 좌우 버튼이나 수치로 플랩 끝선에 십자선을 정확히 맞춥니다.")

col_a, col_b = st.columns(2)
with col_a:
    st.markdown("**[시작점: 파란 십자선]**")
    p1_x = st.number_input("시작 X (%)", 0.0, 100.0, 20.0, 0.2, key="p1x")
    p1_y = st.number_input("시작 Y (%)", 0.0, 100.0, 65.0, 0.2, key="p1y")

with col_b:
    st.markdown("**[끝점: 초록 십자선]**")
    p2_x = st.number_input("끝점 X (%)", 0.0, 100.0, 80.0, 0.2, key="p2x")
    p2_y = st.number_input("끝점 Y (%)", 0.0, 100.0, 65.0, 0.2, key="p2y")

# 좌표 변환
x1, y1 = int(w_orig * p1_x / 100.0), int(h_orig * p1_y / 100.0)
x2, y2 = int(w_orig * p2_x / 100.0), int(h_orig * p2_y / 100.0)

# 거리 산출
dx_mm = abs(x2 - x1) * orig_px_to_mm
dy_mm = abs(y2 - y1) * orig_px_to_mm

st.write("---")
st.subheader("📏 최종 산출 결과")

if "가로" in measure_type:
    st.metric("↔️ 실측 가로 폭", f"{dx_mm:.1f} mm")
    st.info(f"👉 **추천 매거진 가이드 세팅 폭:** **`{dx_mm + clearance:.1f} mm`** (공차 {clearance}mm 포함)")
else:
    st.metric("↕️ 실측 세로 길이", f"{dy_mm:.1f} mm")
    st.info(f"👉 **추천 세로 가이드 세팅값:** **`{dy_mm + clearance:.1f} mm`** (공차 {clearance}mm 포함)")

# 4. 시각화 (전체 사진 + 마커 표시 + 십자선)
draw_img = img_bgr.copy()
cv2.aruco.drawDetectedMarkers(draw_img, corners, ids)

# 십자선 표기 (파랑 / 초록)
cv2.drawMarker(draw_img, (x1, y1), (255, 50, 50), cv2.MARKER_CROSS, 40, 2)
cv2.drawMarker(draw_img, (x2, y2), (50, 255, 50), cv2.MARKER_CROSS, 40, 2)
cv2.line(draw_img, (x1, y1), (x2, y2), (0, 0, 255), 2)

st.write("📸 **전체 정렬 확인**")
st.image(cv2.cvtColor(draw_img, cv2.COLOR_BGR2RGB), use_container_width=True)

# 5. [핵심] 양 끝점 모서리 돋보기 뷰 (정밀 타격용)
st.write("🔍 **양 끝점 돋보기 확대 뷰 (모서리 정밀 확인)**")
crop_size = int(min(w_orig, h_orig) * 0.08)

def get_crop(pt):
    x, y = pt
    ymin, ymax = max(0, y - crop_size), min(h_orig, y + crop_size)
    xmin, xmax = max(0, x - crop_size), min(w_orig, x + crop_size)
    crop = draw_img[ymin:ymax, xmin:xmax]
    return cv2.resize(crop, (200, 200), interpolation=cv2.INTER_NEAREST)

z_col1, z_col2 = st.columns(2)
with z_col1:
    st.caption("파란 십자선 돋보기")
    st.image(cv2.cvtColor(get_crop((x1, y1)), cv2.COLOR_BGR2RGB), width=160)
with z_col2:
    st.caption("초록 십자선 돋보기")
    st.image(cv2.cvtColor(get_crop((x2, y2)), cv2.COLOR_BGR2RGB), width=160)
