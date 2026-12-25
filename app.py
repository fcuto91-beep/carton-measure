import streamlit as st
import cv2
import numpy as np
from PIL import Image
from streamlit_image_coordinates import streamlit_image_coordinates

st.set_page_config(page_title="단상자 정밀 측정기", layout="centered")
st.title("📦 단상자 줌 & 정밀 측정기")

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

aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
parameters = cv2.aruco.DetectorParameters()
detector = cv2.aruco.ArucoDetector(aruco_dict, parameters)
corners, ids, _ = detector.detectMarkers(gray)

if ids is None or len(ids) == 0:
    st.error("⚠️ ArUco 마커를 인식하지 못했습니다. 네 모서리 마커가 가려지지 않게 촬영해 주세요.")
    st.stop()

perimeters = [cv2.arcLength(c, True) for c in corners]
avg_perimeter = np.mean(perimeters)
orig_px_to_mm = (marker_size_mm * 4) / avg_perimeter

st.success(f"✅ 마커 {len(ids)}개 인식 완료 (1px = {orig_px_to_mm:.4f} mm)")

st.write("🔍 **사진 확대 배율 선택:**")
zoom_level = st.select_slider(
    "배율 조절",
    options=[1.0, 1.5, 2.0, 3.0, 4.0, 5.0],
    value=2.0,
    format_func=lambda x: f"{x:.1f}배"
)

base_w = 360
disp_w = int(base_w * zoom_level)
