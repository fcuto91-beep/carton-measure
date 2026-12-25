import streamlit as st
import cv2
import numpy as np

st.set_page_config(page_title="단상자 정밀 측정기", layout="centered")
st.title("📦 단상자 정밀 측정기")

marker_size_mm = st.sidebar.number_input("마커 한 변 크기 (mm)", value=40.0, step=1.0)
clearance = st.sidebar.number_input("추가 여유 공차 (mm)", value=1.5, step=0.5)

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
    st.error("⚠️ ArUco 마커를 인식하지 못했습니다. 네 모서리 마커가 보이도록 촬영해 주세요.")
    st.stop()

perimeters = [cv2.arcLength(c, True) for c in corners]
avg_perimeter = np.mean(perimeters)
orig_px_to_mm = (marker_size_mm * 4) / avg_perimeter

st.success(f"✅ 마커 {len(ids)}개 인식 완료 (1px = {orig_px_to_mm:.4f} mm)")

# 측정 포인트 지정 슬라이더 (사진 바로 위 배치)
st.subheader("📍 측정 위치 맞추기")
c1, c2 = st.columns(2)
with c1:
    st.markdown("**[시작점 1]**")
    p1_x = st.slider("1번 가로 (%)", 0.0, 100.0, 30.0, step=0.2)
    p1_y = st.slider("1번 세로 (%)", 0.0, 100.0, 50.0, step=0.2)
with c2:
    st.markdown("**[끝점 2]**")
    p2_x = st.slider("2번 가로 (%)", 0.0, 100.0, 70.0, step=0.2)
    p2_y = st.slider("2번 세로 (%)", 0.0, 100.0, 50.0, step=0.2)

# 원본 픽셀 좌표 계산
pt1 = (int(w_orig * p1_x / 100.0), int(h_orig * p1_y / 100.0))
pt2 = (int(w_orig * p2_x / 100.0), int(h_orig * p2_y / 100.0))

# 이미지 위에 선과 십자선 그리기
draw_img = img_bgr.copy()
cv2.aruco.drawDetectedMarkers(draw_img, corners, ids)

# 1번 십자선 (파랑)
cv2.line(draw_img, (pt1[0] - 25, pt1[1]), (pt1[0] + 25, pt1[1]), (255, 50, 50), 3)
cv2.line(draw_img, (pt1[0], pt1[1] - 25), (pt1[0], pt1[1] + 25), (255, 50, 50), 3)

# 2번 십자선 (초록)
cv2.line(draw_img, (pt2[0] - 25, pt2[1]), (pt2[0] + 25, pt2[1]), (50, 255, 50), 3)
cv2.line(draw_img, (pt2[0], pt2[1] - 25), (pt2[0], pt2[1] + 25), (50, 255, 50), 3)

# 연결선
cv2.line(draw_img, pt1, pt2
