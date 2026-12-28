import streamlit as st
import streamlit.components.v1 as cp
import cv2
import numpy as np
import base64

st.set_page_config(page_title="단상자/접시 측정기", layout="centered")

mk_mm = st.sidebar.number_input("마커 한 변 크기 (mm)", value=40.0, step=1.0)
clr = st.sidebar.number_input("가이드 여유 공차 (mm)", value=1.5, step=0.5)

st.title("📦 단상자 & 원형 접시 정밀 측정기")

up = st.file_uploader("📷 단상자/접시 사진 업로드", type=["jpg", "jpeg", "png"])

if up is None:
    st.info("사진을 올리거나 브라우저에서 클립보드 이미지를 붙여넣기(Ctrl+V) 하세요.")
    st.stop()

file_bytes = np.asarray(bytearray(up.read()), dtype=np.uint8)
img_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
h_orig, w_orig = img_bgr.shape[:2]
gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

ad = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
dp = cv2.aruco.DetectorParameters()
dp.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
det = cv2.aruco.ArucoDetector(ad, dp)
corners, ids, _ = det.detectMarkers(gray)

if ids is None or len(ids) == 0:
    st.error("⚠️ 마커를 인식하지 못했습니다. 네 모서리가 보이게 촬영해 주세요.")
    st.stop()

perims = [cv2.arcLength(c, True) for c in corners]
px_to_mm = (mk_mm * 4.0) / np.mean(perims)

st.success(f"✅ 마커 {len(ids)}개 인식 완료 (1px = {px_to_mm:.4f} mm)")

cv2.aruco.drawDetectedMarkers(img_bgr, corners, ids)
_, buf = cv2.imencode(".jpg", img_bgr, [cv2.IMWRITE_JPEG_QUALITY, 85])
b64 = base64.b64encode(buf).decode("utf-8")

h_
