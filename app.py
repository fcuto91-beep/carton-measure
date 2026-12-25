import streamlit as st
import cv2
import numpy as np

st.set_page_config(page_title="자재 외곽 자동 측정기 v2.0", layout="centered")
st.title("📦 자재 외곽 자동 탐지 측정기 (v2.0)")

# 1. 사이드바 설정
st.sidebar.header("⚙️ 기준 설정")
marker_size_mm = st.sidebar.number_input("마커 한 변 크기 (mm)", value=40.0, step=1.0)
clearance = st.sidebar.number_input("가이드 여유 공차 (mm)", value=1.5, step=0.5)

up = st.file_uploader("📷 측정할 자재 사진 업로드", type=["jpg", "jpeg", "png"])

if up is None:
    st.info("커팅 매트 위에 케이스나 원형 용기를 올리고 촬영한 사진을 올려주세요.")
    st.stop()

# 이미지 읽기
file_bytes = np.asarray(bytearray(up.read()), dtype=np.uint8)
img_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
h_orig, w_orig = img_bgr.shape[:2]
gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

# 2. ArUco 마커 검출
aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
parameters = cv2.aruco.DetectorParameters()
parameters.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
detector = cv2.aruco.ArucoDetector(aruco_dict, parameters)
corners, ids, _ = detector.detectMarkers(gray)

if ids is None or len(ids) < 4:
    st.error(f"⚠️ 네 모서리 마커 4개가 모두 인식되어야 자동 평면 보정이 가능합니다. (현재 인식: {0 if ids is None else len(ids)}개)")
    st.stop()

# 마커 ID별 중심점 정렬 (ID: 0, 1, 2, 3)
marker_map = {}
for i, marker_id in enumerate(ids.flatten()):
    c = corners[i][0]
    marker_map[marker_id] = np.mean(c, axis=0)

# 4개 마커(0=좌상, 1=우상, 2=우하, 3=좌하) 확인
needed_ids = [0, 1, 2,
