import streamlit as st
import cv2
import numpy as np

st.set_page_config(page_title="단상자/접시 정밀 측정기", layout="centered")
st.title("📦 단상자 & 원형 접시 정밀 측정기")

marker_mm = st.sidebar.number_input("마커 한 변 크기 (mm)", value=40.0, step=1.0)
clr = st.sidebar.number_input("가이드 여유 공차 (mm)", value=1.5, step=0.5)

# 측정 모드 선택
mode = st.radio("🎯 측정 모드 선택", ["🔵 원형 접시 (원클릭 자동 탐지)", "↔️ 사각 케이스 (양 끝점 측정)"], horizontal=True)

up = st.file_uploader("📷 단상자/접시 사진 업로드 (또는 이미지 복사 후 Ctrl+V)", type=["jpg", "jpeg", "png"])

if up is None:
    st.info("사진을 올리거나 클립보드 이미지를 붙여넣어 주세요.")
    st.stop()

file_bytes = np.asarray(bytearray(up.read()), dtype=np.uint8)
img_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
h_orig, w_orig = img_bgr.shape[:2]
gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

# 1. ArUco 마커 자동 인식 (DICT_4X4_50)
aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
parameters = cv2.aruco.DetectorParameters()
parameters.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
detector = cv2.aruco.ArucoDetector(aruco_dict, parameters)
corners, ids, _ = detector.detectMarkers(gray)

if ids is None or len(ids) == 0:
    st.error("⚠️ 마커를 인식하지 못했습니다. 네 모서리가 보이게 촬영해 주세요.")
    st.stop()

# 1px당 mm 스케일 계산
perims = [cv2.arcLength(c, True) for c in corners]
orig_px_to_mm = (marker_mm * 4.0) / np.mean(perims)

st.success(f"✅ ArUco 마커 {len(ids)}개 인식 완료 (1px = {orig_px_to_mm:.4f} mm)")

# 시각화용 이미지 생성
draw_img = img_bgr.copy()
cv2.aruco.drawDetectedMarkers(draw_img, corners, ids)

st.write("---")
st.subheader("📏 측정 결과")

if "원형" in mode:
    # 2-A. 원형 접시 자동 엣지 탐지 모드
    st.caption("👉 접시 내부 중심 부근의 대략적인 위치(%)를 맞춰주세요. 외곽선은 알아서 자동 탐지합니다.")
    c1, c2 = st.columns(2)
