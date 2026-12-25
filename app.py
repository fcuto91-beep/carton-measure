import streamlit as st
import cv2
import numpy as np

st.set_page_config(page_title="단상자 정밀 측정기", layout="centered")
st.title("📦 단상자 정밀 측정기")

marker_size_mm = st.sidebar.number_input(
    "마커 크기 (mm)",
    value=40.0,
    step=1.0
)
clearance = st.sidebar.number_input(
    "여유 공차 (mm)",
    value=1.5,
    step=0.5
)

uploaded_file = st.file_uploader(
    "📷 단상자 사진 업로드",
    type=["jpg", "jpeg", "png"]
)

if uploaded_file is None:
    st.info("단상자 사진을 먼저 올려주세요.")
    st.stop()

file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8)
img_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
h_orig = img_bgr.shape[0]
w_orig = img_bgr.shape[1]
gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
parameters = cv2.aruco.DetectorParameters()
detector = cv2.aruco.ArucoDetector(aruco_dict, parameters)
corners, ids, _ = detector.detectMarkers(gray)

if ids is None or len(ids) == 0:
    st.error("⚠️ ArUco 마커를 인식하지 못했습니다.")
    st.stop()

perimeters = [cv2.arcLength(c, True) for c in corners]
avg_perimeter = np.mean(perimeters)
orig_px_to_mm = (marker_size_mm * 4.0) / avg_perimeter

st.success(f"✅ 마커 {len(ids)}개 인식 완료 (1px = {orig_px_to_mm:.4f} mm)")

st.subheader("📍 측정 포인트 맞추기")
c1, c2 = st.columns(2)

with c1:
    st.markdown("**[시작점 1]**")
    p1_x = st.slider(
        "1번 가로 %",
        min_value=0.0,
        max_value=100.0,
        value=30.0,
        step=0.2
    )
    p1_y = st.slider(
        "1번 세로 %",
        min_value=0.0,
        max_value=100.0,
        value=50.0,
        step=0.2
    )

with c2:
    st.markdown("**[끝점 2]**")
    p2_x = st.slider(
        "2번 가로 %",
        min_value=0.0,
        max_value=100.0,
        value=70.0,
        step=0.2
    )
    p2_y = st.slider(
        "2번 세로 %",
        min_value=0.0,
