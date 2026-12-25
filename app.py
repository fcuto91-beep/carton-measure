import streamlit as st
import cv2
import numpy as np

st.set_page_config(page_title="단상자 원터치 정밀 측정기", layout="centered")
st.title("📦 단상자 원터치 정밀 측정기")

# 1. 기준 설정
marker_size_mm = st.sidebar.number_input("마커 한 변 크기 (mm)", value=40.0, step=1.0)
clearance = st.sidebar.number_input("추가 여유 공차 (mm)", value=1.5, step=0.5)

# 세션 상태(터치 좌표 저장용) 초기화
if "points" not in st.session_state:
    st.session_state.points = []

uploaded_file = st.file_uploader("📷 단상자 사진 업로드", type=["jpg", "jpeg", "png"])

if uploaded_file is not None:
    file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8)
    img_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
    h_orig, w_orig = img_bgr.shape[:2]
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

    # ArUco 마커 인식
    aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    parameters = cv2.aruco.DetectorParameters()
    detector = cv2.aruco.ArucoDetector(aruco_dict, parameters)
    corners, ids, _ = detector.detectMarkers(gray)

    if ids is None or len(ids) == 0:
        st.error("⚠️ ArUco 마커를 인식하지 못했습니다. 네 귀퉁이 마커가 모두 나오게 찍어주세요.")
        st.stop()

    # 스케일 계산
    perimeters = [cv2.arcLength(c, True) for c in corners]
    avg_perimeter = np.mean(perimeters)
    orig_px_to_mm = (marker_size_mm * 4) / avg_perimeter

    st.success(f"✅ 마커 {len(ids)}개 인식 완료 (1px = {orig_px_to_mm:.4f} mm)")

    # 모바일 표시용 이미지 리사이즈 (가로 360px)
    disp_w = 360
    scale = disp_w / float(w_orig)
    disp_h = int(h_orig * scale)

    display_img = cv2.resize(img_bgr, (disp_w, disp_h))
    cv2.aruco.drawDetectedMarkers(display_img, [c * scale for c in corners], ids)

    # 조작 버튼 영역
    btn_col1, btn_col2 = st.columns(2)
    with btn_col1:
        if st.button("🔄 포인트 초기화 (다시 찍기)"):
            st.session_state.points = []
            st.rerun()

    st.write("👉 **아래 슬라이더로 측정 부위를 지정하세요 (모바일 완벽 대응)**")

    # 모바일 터치 오작동을 방지하는 정밀 좌표 지정
    c_p1, c_p2 = st.columns(2)
    with c_p1:
        st.markdown("**[시작점 A]**")
        p1_x = st.slider("A 가로 위치 (%)", 0, 100, 35, key="p1x")
        p1_y = st.slider("A 세로 위치 (%)", 0, 100, 50, key="p1y")
    with c_p2:
        st.markdown("**[끝점 B]**")
        p2_x = st.slider("B 가로 위치 (%)", 0, 100, 65, key="p2x")
        p2_y = st.slider("B 세로 위치 (%)", 0, 100, 50, key="p2y")

    pt1 = (int(disp_w * p1_x / 100), int(disp_h * p1_y / 100))
    pt2 = (int(disp_w * p2_x / 100), int(disp_h * p2_y / 100))

    # 원본 좌표 환산
    orig_pt1 = (pt1[0] / scale, pt1[1] / scale)
    orig_pt2 = (pt2[0] / scale, pt2[1] / scale)

    # 거리 계산
    dist_px = np.sqrt((orig_pt2[0] - orig_pt1[0])**2 + (orig_pt2[1] - orig_pt1[1])**2)
    dist_mm = dist_px * orig_px_to_mm
    dx_mm = abs(orig_pt2[0] - orig_pt1[0]) * orig_px_to_mm
    dy_mm = abs(orig_pt2[1] - orig_pt1[1]) * orig_px_to_mm

    # 화면에 선과 점 표시
    cv2.line(display_img, pt1, pt2, (0, 0, 255), 2)
    cv2.circle(display_img, pt1, 6, (255, 0, 0), -1)  # 파란색 A점
    cv2.circle(display_img, pt2, 6, (0, 255, 0), -1)  # 초록색 B점
    cv2.putText(display_img, "A", (pt1[0] - 10, pt1[1] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2)
    cv2.putText(display_img, "B", (pt2[0] + 5, pt2[1] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

    # 결과 표기
    st.markdown("---")
    st.subheader("📏 측정 결과")
    m1, m2, m3 = st.columns(3)
    m1.metric("실측 직선 거리", f"{dist_mm:.1f} mm")
    m2.metric("가로폭 (ΔX)", f"{dx_mm:.1f} mm")
    m3.metric("세로길이 (ΔY)", f"{dy_mm:.1f} mm")
    st.info(f"👉 **추천 카토너 세팅값:** **`{dist_mm + clearance:.1f} mm`** (여유 공차 {clearance}mm 포함)")

    # 최종 이미지 출력
    res_rgb = cv2.cvtColor(display_img, cv2.COLOR_BGR2RGB)
    st.image(res_rgb, caption="A(파랑) = 시작점 / B(초록) = 끝점", use_container_width=True)
else:
    st.info("단상자 사진을 먼저 올려주세요.")
