import streamlit as st
import streamlit.components.v1 as cp
import cv2
import numpy as np
import base64

st.set_page_config(page_title="단상자/접시 정밀 측정기 v1.2", layout="centered")

marker_mm = st.sidebar.number_input("마커 한 변 크기 (mm)", value=40.0, step=1.0)
clearance = st.sidebar.number_input("가이드 여유 공차 (mm)", value=1.5, step=0.5)

st.title("📦 단상자 & 원형 접시 정밀 측정기")

up = st.file_uploader("📷 단상자/접시 사진 업로드", type=["jpg", "jpeg", "png"])

if up is None:
    st.info("사진을 올리거나 화면에 클립보드 이미지를 붙여넣기(Ctrl+V) 하세요.")
    st.stop()

file_bytes = np.asarray(bytearray(up.read()), dtype=np.uint8)
img_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
h_orig, w_orig = img_bgr.shape[:2]
gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

# ArUco 마커 검출 (DICT_4X4_50)
aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
parameters = cv2.aruco.DetectorParameters()
parameters.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
detector = cv2.aruco.ArucoDetector(aruco_dict, parameters)
corners, ids, _ = detector.detectMarkers(gray)

if ids is None or len(ids) == 0:
    st.error("⚠️ ArUco 마커를 인식하지 못했습니다. 네 모서리가 보이게 촬영해 주세요.")
    st.stop()

perims = [cv2.arcLength(c, True) for c in corners]
orig_px_to_mm = (marker_mm * 4.0) / np.mean(perims)

st.success(f"✅ ArUco 마커 {len(ids)}개 인식 완료 (1px = {orig_px_to_mm:.4f} mm)")

# 사진 위에 마커 표시
cv2.aruco.drawDetectedMarkers(img_bgr, corners, ids)
_, buffer = cv2.imencode(".jpg", img_bgr, [cv2.IMWRITE_JPEG_QUALITY, 85])
img_base64 = base64.b64encode(buffer).decode("utf-8")

# 웹 뷰어 HTML (원클릭 원형 탐지 + 두 점 터치 + 붙여넣기 지원)
html_content = f"""
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">
<style>
  body {{ font-family: sans-serif; margin: 4px; background: #fafafa; }}
  .box {{ background: #fff; padding: 10px; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.15); }}
  .mode-bar {{ display: flex; gap: 6px; margin-bottom: 8px; }}
  .m-btn {{ flex: 1; padding: 10px 0; background: #f0f0f0; border: 2px solid #ccc; border-radius: 6px; font-weight: bold; font-size: 13px; }}
  .m-btn.active {{ background: #e3f2fd; color: #1976d2; border-color: #1976d2; }}
  .z-bar {{ display: flex; gap: 4px; margin-bottom: 8px; }}
  .z-btn {{ flex: 1; padding: 6px 0; background: #eee; border: 1px solid #ccc; border-radius: 4px; font-weight: bold; font-size: 12px; }}
  .z-btn.active {{ background: #1976d2; color: #fff; border-color: #1565c0; }}
  #scroll-wrap {{ width: 100%; height: 500px; overflow: auto; border: 2px solid #aaa; border-radius: 4px; background: #222; }}
  canvas {{ display: block; touch-action: pan-x pan-y; cursor: crosshair; }}
  .btn-rst {{ width: 100%; padding: 10px; background: #d32f2f; color: #fff; border: none; border-radius: 6px; font-weight: bold; font-size: 14px; margin-top: 8px; }}
  .res-card {{ background: #e3f2fd; border-left: 5px solid #1976d2; padding: 10px; margin-top: 8px; border-radius: 4px; }}
  .big-num {{ font-size: 22px; font-weight: bold; color: #d32f2f; }}
</style>
</head>
<body>
<div class="box">
  <div style="font-size:13px; font-weight:bold; margin-bottom:4px;">🎯 측정 모드 선택:</div>
  <div class="mode-bar">
    <button class="m-btn active" id="btnModeBox" onclick="setMode('box')">↔️ 사각/케이스 (두 점 터치)</button>
    <button class="m-btn" id="btnModeCircle" onclick="setMode('circle')">🔵 원형 접시 (원클릭 자동)</button>
  </div>

  <div style="font-size:13px; font-weight:bold; margin-bottom:4px;">🔍 확대 배율:</div>
  <div class="z-bar">
    <button class="z-btn active" onclick="chgZoom(1, this)">1.0배</button>
    <button class="z-btn" onclick="chgZoom(1.5, this)">1.5배</button>
    <button class="z-btn" onclick="chgZoom(2, this)">2.0배</button>
    <button class="z-btn" onclick="chgZoom(3, this)">3.0배</button>
  </div>

  <div id="hint
