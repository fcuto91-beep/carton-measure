import streamlit as st 
import cv2 
import numpy as np 
from PIL import Image

st.set_page_config(page_title="단상자 수동/정밀 측정기", layout="centered")

st.title("📦 단상자 포인트 정밀 측정기") 
st.caption("고화질 사진을 올린 후, 원하는 측정 포인트(두 점)를 지정하여 거리를 계산합니다.")

# 1. 사이드바 설정 
st.sidebar.header("⚙️ 기준 설정") 
marker_size_mm = st.sidebar.number_input("ArUco 마커 한 변 크기 (mm)", value=40.0, step=1.0) 
clearance = st.sidebar.number_input("추가 여유 공차 (mm)", value=1.5, step=0.5)

# 2. 사진 업로드 (촬영 대신 폰 앨범/파일 선택) 
uploaded_file = st.file_uploader("📷 단상자 사진 업로드 (고화질 사진 선택)", type=["jpg", "jpeg", "png"])

if uploaded_file is not None: 
    # 이미지 로드 
    file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8) 
    img = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR) 
    h, w = img.shape[:2] 
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 3. ArUco 마커 인식 및 스케일(mm/px) 계산 
    aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50) 
    parameters = cv2.aruco.DetectorParameters() 
    detector = cv2.aruco.ArucoDetector(aruco_dict, parameters) 
    corners, ids, _ = detector.detectMarkers(gray)

    if ids is not None and len(ids) >= 1: 
        # 검출된 마커 둘레 기준 스케일 산출 
        perimeters = [cv2.arcLength(c, True) for c in corners] 
        avg_perimeter = np.mean(perimeters) 
        px_to_mm = (marker_size_mm * 4) / avg_perimeter

        st.success(f"✅ 마커 {len(ids)}개 인식 완료! (스케일: 1px = {px_to_mm:.4f} mm)")

        # 4. 측정 모드 선택 
        st.markdown("---") 
        st.subheader("📍 측정 포인트 지정") 
        st.write("사진 상에서 측정하고 싶은 부위의 **시작점과 끝점 비율(0~100%)**을 슬라이더로 조절하세요.")

        # 마커 표시 시각화 
        display_img = img.copy() 
        cv2.aruco.drawDetectedMarkers(display_img, corners, ids)

        col1, col2 = st.columns(2) 
        with col1: 
            st.markdown("**[포인트 1: 시작점]**") 
            p1_x = st.slider("점 1 가로 (X %)", 0, 100, 30) 
            p1_y = st.slider("점 1 세로 (Y %)", 0, 100, 50) 
        with col2: 
            st.markdown("**[포인트 2: 끝점]**") 
            p2_x = st.slider("점 2 가로 (X %)", 0, 100, 70) 
            p2_y = st.slider("점 2 세로 (Y %)", 0, 100, 50)
 
        # 픽셀 좌표 변환 
        pt1 = (int(w * p1_x / 100), int(h * p1_y / 100)) 
        pt2 = (int(w * p2_x / 100), int(h * p2_y / 100))

        # 두 점 사이 픽셀 거리 및 mm 환산 
        dist_px = np.sqrt((pt2[0] - pt1[0])**2 + (pt2[1] - pt1[1])**2) 
        dist_mm = dist_px * px_to_mm

        # 가로/세로 성분별 길이 
        dx_mm = abs(pt2[0] - pt1[0]) * px_to_mm 
        dy_mm = abs(pt2[1] - pt1[1]) * px_to_mm

        # 이미지 위에 측정 선과 점 그리기 
        cv2.line(display_img, pt1, pt2, (0, 0, 255), max(2, int(w/500))) 
        cv2.circle(display_img, pt1, max(5, int(w/200)), (255, 0, 0), -1) 
        cv2.circle(display_img, pt2, max(5, int(w/200)), (0, 255, 0), -1)

        # 결과 출력 
        st.markdown("---") 
        st.subheader("📏 측정 결과") 
        m_col1, m_col2, m_col3 = st.columns(3) 
        with m_col1: 
            st.metric("직선 거리", f"{dist_mm:.1f} mm") 
        with m_col2: 
            st.metric("가로 성분(ΔX)", f"{dx_mm:.1f} mm") 
        with m_col3: 
            st.metric("세로 성분(ΔY)", f"{dy_mm:.1f} mm")

        st.info(f"👉 **추천 가이드 폭(여유 공차 {clearance}mm 포함):** **`{dist_mm + clearance:.1f} mm`**")

        # 결과 이미지 표시 
        res_rgb = cv2.cvtColor(display_img, cv2.COLOR_BGR2RGB) 
        st.image(res_rgb, caption="파란점 = 시작점 / 초록점 = 끝점", use_container_width=True)

    else: 
        st.error("ArUco 마커를 인식하지 못했습니다. 모서리 마커 4개가 또렷하게 나온 고화질 사진을 올려주세요.") 
