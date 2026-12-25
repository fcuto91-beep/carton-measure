import streamlit as st 
import cv2 
import numpy as np

st.set_page_config(page_title="로터리카토너 단상자 자동 측정", layout="centered")

st.title("📦 단상자 자동 측정 & 세팅기") 
st.write("베이스판 위에 단상자를 올리고 사진을 찍거나 올려주세요.")

st.sidebar.header("⚙️ 기본 설정") 
marker_size_mm = st.sidebar.number_input("마커 한 변 크기 (mm)", value=40.0, step=1.0) 
clearance = st.sidebar.number_input("매거진 여유 공차 (mm)", value=1.5, step=0.5)

img_file = st.camera_input("📷 단상자 촬영하기")

if img_file is not None: 
    file_bytes = np.asarray(bytearray(img_file.read()), dtype=np.uint8) 
    img = cv2.imdecode(file_bytes, 1) 
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50) 
    parameters = cv2.aruco.DetectorParameters() 
    detector = cv2.aruco.ArucoDetector(aruco_dict, parameters) 
    corners, ids, _ = detector.detectMarkers(gray)

    if ids is not None and len(ids) >= 1: 
        marker_perimeters = [cv2.arcLength(c, True) for c in corners] 
        avg_perimeter_px = np.mean(marker_perimeters) 
        px_to_mm = (marker_size_mm * 4) / avg_perimeter_px

        mask_markers = np.zeros_like(gray) 
        for c in corners: 
            cv2.fillPoly(mask_markers, [np.int32(c)], 255)

        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV) 
        lower_green = np.array([35, 30, 30]) 
        upper_green = np.array([85, 255, 255]) 
        green_mask = cv2.inRange(hsv, lower_green, upper_green)

        carton_mask = cv2.bitwise_not(green_mask) 
        carton_mask = cv2.bitwise_and(carton_mask, cv2.bitwise_not(mask_markers))

        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7)) 
        carton_mask = cv2.morphologyEx(carton_mask, cv2.MORPH_OPEN, kernel) 
        carton_mask = cv2.morphologyEx(carton_mask, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(carton_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        if contours: 
            c_max = max(contours, key=cv2.contourArea) 
            x, y, w, h = cv2.boundingRect(c_max)

            width_mm = w * px_to_mm 
            height_mm = h * px_to_mm 
            magazine_width = width_mm + clearance

            st.success("✅ 측정이 완료되었습니다!")

            col1, col2 = st.columns(2) 
            with col1: 
                st.metric("펼친 단상자 폭 (W)", f"{width_mm:.1f} mm") 
            with col2: 
                st.metric("펼친 단상자 길이 (L)", f"{height_mm:.1f} mm")

            st.markdown("---") 
            st.subheader("🔧 추천 카토너 세팅값") 
            st.info(f"👉 **매거진 가이드 세팅 폭:** **`{magazine_width:.1f} mm`** (여유 공차 {clearance}mm 포함)")

            cv2.rectangle(img, (x, y), (x + w, y + h), (0, 0, 255), 3) 
            result_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB) 
            st.image(result_rgb, caption="검출된 단상자 영역", use_container_width=True) 
        else: 
            st.error("단상자 윤곽선을 찾지 못했습니다. 조명이나 위치를 확인해 주세요.") 
    else: 
        st.error("ArUco 마커를 인식하지 못했습니다. 모서리가 잘 보이도록 촬영해 주세요.") 
