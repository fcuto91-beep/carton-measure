import streamlit as st
import cv2
import numpy as np
from PIL import Image
from streamlit_image_coordinates import streamlit_image_coordinates

st.set_page_config(page_title="단상자 원터치 측정기", layout="centered")
st.title("📦 단상자 원터치 측정기")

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
    st.error("ArUco 마커를 인식하지 못했습니다. 모서리 마커가 보이도록 촬영해 주세요.")
    st.stop()

perimeters = [cv2.arcLength(c, True) for c in corners]
avg_perimeter = np.mean(perimeters)
orig_px_to_mm = (marker_size_mm * 4) / avg_perimeter

st.success(f"✅ 마커 {len(ids)}개 인식 완료 (1px = {orig_px_to_mm:.4f} mm)")

# 모바일 표시용 크기 (가로 350px 고정)
disp_w = 350
scale = disp_w / float(w_orig)
disp_h = int(h_orig * scale)

annotated = cv2.resize(img_bgr, (disp_w, disp_h))
cv2.aruco.drawDetectedMarkers(annotated, [c * scale for c in corners], ids)

# 등록된 점 및 선 그리기
for i, pt in enumerate(st.session_state.pts):
    color = (255, 0, 0) if i == 0 else (0, 255, 0)
    cv2.circle(annotated, (int(pt[0] * scale), int(pt[1] * scale)), 6, color, -1)
if len(st.session_state.pts) == 2:
    p1 = (int(st.session_state.pts[0][0] * scale), int(st.session_state.pts[0][1] * scale))
    p2 = (int(st.session_state.pts[1][0] * scale), int(st.session_state.pts[1][1] * scale))
    cv2.line(annotated, p1, p2, (0, 0, 255), 2)

col_btn, _ = st.columns([1, 1])
with col_btn:
    if st.button("🔄 포인트 초기화"):
        st.session_state.pts = []
        st.rerun()

st.write("👉 **사진 위에서 측정할 두 점을 차례로 터치하세요.**")

pil_img = Image.fromarray(cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB))
value = streamlit_image_coordinates(pil_img, key="pil")

if value is not None:
    clicked_x = value["x"] / scale
    clicked_y = value["y"] / scale
    new_pt = (clicked_x, clicked_y)

    if len(st.session_state.pts) == 0:
        st.session_state.pts.append(new_pt)
        st.rerun()
    elif len(st.session_state.pts) == 1:
        prev_pt = st.session_state.pts[0]
        # 같은 지점 중복 클릭 방지
        if np.hypot(new_pt[0] - prev_pt[0], new_pt[1] - prev_pt[1]) > 5:
            st.session_state.pts.append(new_pt)
            st.rerun()

if len(st.session_state.pts) == 2:
    p1 = st.session_state.pts[0]
    p2 = st.session_state.pts[1]
    dist_px = np.hypot(p2[0] - p1[0], p2[1] - p1[1])
    dist_mm = dist_px * orig_px_to_mm
    dx_mm = abs(p2[0] - p1[0]) * orig_px_to_mm
    dy_mm = abs(p2[1] - p1[1]) * orig_px_to_mm

    st.markdown("---")
    st.subheader("📏 측정 결과")
    c1, c2, c3 = st.columns(3)
    c1.metric("실측 직선 거리", f"{dist_mm:.1f} mm")
    c2.metric("가로폭 (ΔX)", f"{dx_mm:.1f} mm")
    c3.metric("세로길이 (ΔY)", f"{dy_mm:.1f} mm")
    st.info(f"👉 **추천 카토너 세팅값:** **`{dist_mm + clearance:.1f} mm`** (여유 공차 {clearance}mm 포함)")
elif len(st.session_state.pts) == 1:
    st.warning("두 번째 끝점을 터치해 주세요.")
