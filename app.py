import streamlit as st
import cv2
import numpy as np
from PIL import Image
from streamlit_drawable_canvas import st_canvas

st.set_page_config(page_title="단상자 원터치 정밀 측정기", layout="centered")

st.title("📦 단상자 원터치 정밀 측정기")
st.caption("사진을 올린 후, 측정하고 싶은 두 지점(플랩 끝 등)을 손가락으로 직접 터치하세요.")

# 1. 사이드바 설정
st.sidebar.header("⚙️ 기준 설정")
marker_size_mm = st.sidebar.number_input("마커 한 변 크기 (mm)", value=40.0, step=1.0)
clearance = st.sidebar.number_input("추가 여유 공차 (mm)", value=1.5, step=0.5)

# 2. 사진 업로드
uploaded_file = st.file_uploader("📷 단상자 사진 업로드 (선명한 사진 선택)", type=["jpg", "jpeg", "png"])

if uploaded_file is not None:
    # 이미지 로드
    file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8)
    img_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
    h_orig, w_orig = img_bgr.shape[:2]
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

    # 3. ArUco 마커 자동 인식 및 스케일(mm/px) 계산
    aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    parameters = cv2.aruco.DetectorParameters()
    detector = cv2.aruco.ArucoDetector(aruco_dict, parameters)
    corners, ids, _ = detector.detectMarkers(gray)

    if ids is not None and len(ids) >= 1:
        # 마커 둘레 기준 원본 스케일 계산
        perimeters = [cv2.arcLength(c, True) for c in corners]
        avg_perimeter = np.mean(perimeters)
        orig_px_to_mm = (marker_size_mm * 4) / avg_perimeter

        st.success(f"✅ 마커 {len(ids)}개 인식 완료! 아래 사진에서 원하는 두 점을 터치하세요.")

        # 모바일 화면 크기에 맞게 캔버스 크기 축소 (가로 350px 기준)
        canvas_width = 350
        scale_ratio = canvas_width / float(w_orig)
        canvas_height = int(h_orig * scale_ratio)

        # 표시용 PIL 이미지 준비 (마커 위치 표시 포함)
        annotated_bgr = img_bgr.copy()
        cv2.aruco.drawDetectedMarkers(annotated_bgr, corners, ids)
        img_rgb = cv2.cvtColor(annotated_bgr, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(img_rgb).resize((canvas_width, canvas_height))

        # 4. 터치 캔버스 영역
        st.write("👉 **측정할 시작점과 끝점을 차례대로 터치하세요.** (잘못 찍었으면 오른쪽 휴지통 버튼 클릭)")

        canvas_result = st_canvas(
            fill_color="rgba(255, 0, 0, 0.3)",
            stroke_width=6,
            stroke_color="#FF0000",
            background_image=pil_img,
            update_streamlit=True,
            height=canvas_height,
            width=canvas_width,
            drawing_mode="point",
            point_display_radius=5,
            key="canvas",
        )

        # 5. 터치된 점 좌표 계산 및 거리 산출
        points = []
        if canvas_result.json_data is not None:
            objects = canvas_result.json_data.get("objects", [])
            for obj in objects:
                if obj.get("type") == "circle":
                    # 캔버스 좌표 -> 원본 이미지 좌표로 복원
                    cx = obj.get("left") / scale_ratio
                    cy = obj.get("top") / scale_ratio
                    points.append((cx, cy))

        if len(points) >= 2:
            # 마지막으로 찍힌 두 점 계산
            p1 = points[-2]
            p2 = points[-1]

            dist_px = np.sqrt((p2[0] - p1[0])**2 + (p2[1] - p1[1])**2)
            dist_mm = dist_px * orig_px_to_mm
            dx_mm = abs(p2[0] - p1[0]) * orig_px_to_mm
            dy_mm = abs(p2[1] - p1[1]) * orig_px_to_mm

            st.markdown("---")
            st.subheader("📏 측정 결과")
            c1, c2, c3 = st.columns(3)
            with c1:
                st.metric("직선 실측 거리", f"{dist_mm:.1f} mm")
            with c2:
                st.metric("가로폭 (ΔX)", f"{dx_mm:.1f} mm")
            with c3:
                st.metric("세로길이 (ΔY)", f"{dy_mm:.1f} mm")

            st.info(f"👉 **추천 카토너 세팅값:** **`{dist_mm + clearance:.1f} mm`** (여유 공차 {clearance}mm 포함)")
        elif len(points) == 1:
            st.warning("끝점을 한 번 더 터치해 주세요.")
        else:
            st.info("사진 위의 시작점과 끝점을 차례로 터치해 주세요.")

    else:
        st.error("ArUco 마커를 인식하지 못했습니다. 네 모서리 마커가 가려지지 않은 선명한 사진을 올려주세요.")
