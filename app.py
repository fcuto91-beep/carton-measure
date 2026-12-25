import streamlit as st
import cv2
import numpy as np
from PIL import Image
from streamlit_image_coordinates import streamlit_image_coordinates

st.set_page_config(page_title="단상자 초정밀 측정기", layout="centered")
st.title("📦 단상자 초정밀 줌 측정기")

# 기준 설정 (사이드바)
marker_size_mm = st.sidebar.number_input("마커 한 변 크기 (mm)", value=40.0, step=1.0)
clearance = st.sidebar.number_input("추가 여유 공차 (mm)", value=1.5, step=0.5)

if "pts" not in st.session_state:
    st.session_state.pts = []

uploaded_file = st.file_uploader("📷 단상자 사진 업로드", type=["jpg", "jpeg", "png"])

if uploaded_file is None:
    st.info("단상자 사진을 먼저 올려주세요.")
    st.stop()

file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8)
img_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
h_orig, w_orig = img_bgr.shape[:2]
gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

# ArUco 마커 검출 (4개 모서리 완벽 인식용 파라미터)
aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
parameters = cv2.aruco.DetectorParameters()
parameters.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
detector = cv2.aruco.ArucoDetector(aruco_dict, parameters)
corners, ids, _ = detector.detectMarkers(gray)

if ids is None or len(ids) == 0:
    st.error("⚠️ ArUco 마커를 인식하지 못했습니다. 네 모서리 마커가 가려지지 않게 촬영해 주세요.")
    st.stop()

# 정밀 스케일 계산 (검출된 모든 마커 둘레 평균)
perimeters = [cv2.arcLength(c, True) for c in corners]
avg_perimeter = np.mean(perimeters)
orig_px_to_mm = (marker_size_mm * 4) / avg_perimeter

st.success(f"✅ 마커 {len(ids)}개 완벽 인식 (1px = {orig_px_to_mm:.4f} mm)")

# 확대 배율 설정 (1배부터 최대 5배까지 확대)
st.write("🔍 **사진 확대 배율 선택 (정밀 타격용):**")
zoom_level = st.select_slider(
    "배율 조절",
    options=[1.0, 1.5, 2.0, 3.0, 4.0, 5.0],
    value=2.0,
    format_func=lambda x: f"{x:.1f}배"
)

base_w = 360
disp_w = int(base_w * zoom_level)
scale = disp_w / float(w_orig)
disp_h = int(h_orig * scale)

annotated = cv2.resize(img_bgr, (disp_w, disp_h))
cv2.aruco.drawDetectedMarkers(annotated, [c * scale for c in corners], ids)

# 초미세 십자선 (1픽셀 두께)
for i, pt in enumerate(st.session_state.pts):
    cx = int(pt[0] * scale)
    cy = int(pt[1] * scale)
    color = (255, 50, 50) if i == 0 else (50, 255, 50)
    cv2.line(annotated, (cx - 12, cy), (cx + 12, cy), color, 1)
    cv2.line(annotated, (cx, cy - 12), (cx, cy + 12), color, 1)
    cv2.circle(annotated, (cx, cy), 2, color, -1)

if len(st.session_state.pts) == 2:
    p1 = (int(st.session_state.pts[0][0] * scale), int(st.session_state.pts[0][1] * scale))
    p2 = (int(st.session_state.pts[1][0] * scale), int(st.session_state.pts[1][1] * scale))
    cv2.line(annotated, p1, p2, (0, 0, 255), 1)

col_ctrl1, col_ctrl2 = st.columns([1, 1])
with col_ctrl1:
