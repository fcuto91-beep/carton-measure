import streamlit as st
import cv2
import numpy as np
from PIL import Image
from streamlit_image_coordinates import streamlit_image_coordinates

st.set_page_config(page_title="단상자 정밀 측정기", layout="centered")
st.title("📦 단상자 줌 & 정밀 측정기")

# 사이드바 설정
st.sidebar.header("⚙️ 측정 기준 설정")
marker_size_mm = st.sidebar.number_input("마커 한 변 크기 (mm)", value=40.0, step=1.0)
clearance = st.sidebar.number_input("추가 여유 공차 (mm)", value=1.5, step=0.5)

# 사진 확대 배율 선택 (확대해서 미세하게 찍기 위함)
zoom_level = st.sidebar.radio("🔍 사진 표시 확대 배율", [1.0, 1.5, 2.0, 2.5], index=0)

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

# ArUco 마커 검출 (인식률 향상 파라미터 적용)
aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
parameters = cv2.aruco.DetectorParameters()
parameters.adaptiveThreshConstant = 7
detector = cv2.aruco.ArucoDetector(aruco_dict, parameters)
corners, ids, _ = detector.detectMarkers(gray)

if ids is None or len(ids) == 0:
    st.error("⚠️ ArUco 마커를 인식하지 못했습니다. 모서리 마커가 가려지지 않게 촬영해 주세요.")
    st.stop()

# 스케일(1픽셀당 mm) 계산
perimeters = [cv2.arcLength(c, True) for c in corners]
avg_perimeter = np.mean(perimeters)
orig_px_to_mm = (marker_size_mm * 4) / avg_perimeter

st.success(f"✅ 마커 {len(ids)}개 인식 완료 (1px = {orig_px_to_mm:.4f} mm)")

# 화면 표시 크기 결정 (모바일 기준 350px에 줌 배율 적용)
base_w = 350
disp_w = int(base_w * zoom_level)
scale = disp_w / float(w_orig)
disp_h = int(h_orig * scale)

annotated = cv2.resize(img_bgr, (disp_w, disp_h))
cv2.aruco.drawDetectedMarkers(annotated, [c * scale for c in corners], ids)

# 미세 십자선(Crosshair) 및 얇은 점 표기
for i, pt in enumerate(st.session_state.pts):
    cx = int(pt[0] * scale)
    cy = int(pt[1] * scale)
    color = (255, 50, 50) if i == 0 else (50, 255, 50)  # 시작점 파랑, 끝점 초록

    # 십자선 (1픽셀 두께로 정확한 중심점 표시)
    cv2.line(annotated, (cx - 10, cy), (cx + 10, cy), color, 1)
    cv2.line(annotated, (cx, cy - 10), (cx, cy + 10), color, 1)
    cv2.circle(annotated, (cx, cy), 2, color, -1)

if len(st.session_state.pts) == 2:
    p1 = (int(st.session_state.pts[0][0] * scale), int(st.session_state.pts[0][1] * scale))
    p2 = (int(st.session_state.pts[1][0] * scale), int(st.session_state.pts[1][1] * scale))
    # 얇은 점선 연결 느낌의 1px 실선
    cv2.line(annotated, p1, p2, (0, 0, 255), 1)

# 초기화 버튼
c_btn1, c_btn2 = st.columns([1, 1])
with c_btn1:
    if st.button("🔄 포인트 초기화"):
        st.session_state.pts = []
        st.rerun()

st.caption("👉 측정할 부위의 **시작점과 끝점을 차례로 터치**하세요. (사이드바에서 확대 가능)")

pil_img = Image.fromarray(cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB))
value = streamlit_image_coordinates(pil_img, key=f"pil_{zoom_level}")

if value is not None:
    clicked_x = value["x"] / scale
    clicked_y = value["y"] / scale
    new_pt = (clicked_x, clicked_y)

    if len(st.session_state.pts) == 0:
        st.session_state.pts.append(new_pt)
        st.rerun()
    elif len(st.session_state.pts) == 1:
        prev_pt = st.session_state.pts[0]
        if np.hypot(new_pt[0] - prev_pt[0], new_pt[1] - prev_pt[1]) > (5 / scale):
            st.session_state.pts.append(new_pt)
            st.rerun()

# 결과 계산 및 출력
if len(st.session_state.pts) == 2:
    p1 = st.session_state.pts[0]
    p2 = st.session_state.pts[1]

    # 가로(X), 세로(Y) 성분 분리 계산
    dx_mm = abs(p2[0] - p1[0]) * orig_px_to_mm
    dy_mm = abs(p2[1] - p1[1]) * orig_px_to_mm
    diag_mm = np.hypot(p2[0] - p1[0], p2[1] - p1[1]) * orig_px_to_mm

    st.markdown("---")
    st.subheader("📏 측정 결과 (성분별 분리)")

    col1, col2 = st.columns(2)
    with col1:
        st.metric("↔️ 수평 가로 폭 (ΔX)", f"{dx_mm:.1f} mm")
        st.info(f"👉 **가로 가이드 세팅:** **`{dx_mm + clearance:.1f} mm`**")
    with col2:
        st.metric("↕️ 수직 세로 길이 (ΔY)", f"{dy_mm:.1f} mm")
        st.info(f"👉 **세로 가이드 세팅:** **`{dy_mm + clearance:.1f} mm`**")

    st.caption(f"*(참고: 대각선 직선 거리: {diag_mm:.1f} mm / 여유 공차 {clearance}mm 포함)*")
elif len(st.session_state.pts) == 1:
    st.warning("끝점을 한 번 더 터치해 주세요.")
