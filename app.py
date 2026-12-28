import streamlit as st
import cv2
import numpy as np

st.set_page_config(page_title="단상자/접시 정밀 측정기", layout="centered")
st.title("📦 단상자 & 원형 접시 정밀 측정기")

marker_mm = st.sidebar.number_input("마커 한 변 크기 (mm)", value=40.0, step=1.0)
clr = st.sidebar.number_input("가이드 여유 공차 (mm)", value=1.5, step=0.5)

# 측정 모드 선택
mode = st.radio("🎯 측정 모드 선택", ["🔵 원형 접시 (원클릭 자동 탐지)", "↔️ 사각 케이스 (양 끝점 측정)"], horizontal=True)

up = st.file_uploader("📷 단상자/접시 사진 업로드 (또는 파일 복사 후 Ctrl+V)", type=["jpg", "jpeg", "png"])

if up is None:
    st.info("사진을 업로드하거나 복사한 이미지를 파일창에 붙여넣어 주세요.")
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

# 스케일 계산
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
    with c1:
        cx_pct = st.slider("접시 중심 X (%)", 0.0, 100.0, 50.0, 0.5)
    with c2:
        cy_pct = st.slider("접시 중심 Y (%)", 0.0, 100.0, 50.0, 0.5)

    click_x = int(w_orig * cx_pct / 100.0)
    click_y = int(h_orig * cy_pct / 100.0)

    # 중심점에서 사방 24개 각도로 방사선 엣지 탐색
    rays = 24
    found_radii = []
    max_search_r = int(min(w_orig, h_orig) * 0.45)
    blur_gray = cv2.GaussianBlur(gray, (5, 5), 0)

    for a in range(0, 360, int(360 / rays)):
        rad = np.deg2rad(a)
        cos_val = np.cos(rad)
        sin_val = np.sin(rad)
        prev_val = None

        for r in range(15, max_search_r, 2):
            px = int(click_x + r * cos_val)
            py = int(click_y + r * sin_val)
            if px < 0 or px >= w_orig or py < 0 or py >= h_orig:
                break

            curr_val = float(blur_gray[py, px])
            if prev_val is not None:
                # 명암 차이(엣지) 감지
                if abs(curr_val - prev_val) > 18:
                    found_radii.append(r)
                    break
            prev_val = curr_val

    if len(found_radii) >= 8:
        # 이상치 필터링 후 평균 반경 도출
        avg_radius = np.median(found_radii)
        dia_mm = (avg_radius * 2.0) * orig_px_to_mm

        # 원형 시각화
        cv2.circle(draw_img, (click_x, click_y), int(avg_radius), (0, 0, 255), 3)
        cv2.circle(draw_img, (click_x, click_y), 5, (0, 255, 0), -1)

        m1, m2 = st.columns(2)
        with m1:
            st.metric("🔵 자재 형태", "원형 접시/용기")
            st.metric("외경 실측 지름 (Φ)", f"Φ {dia_mm:.1f} mm")
        with m2:
            st.info(f"👉 **추천 카토너 포켓 폭:** **`{dia_mm + clr:.1f} mm`** (공차 {clr}mm 포함)")
    else:
        st.warning("외곽선을 찾지 못했습니다. 슬라이더로 중심 위치를 조금 조정해 주세요.")

else:
    # 2-B. 사각 케이스 수동 지정 모드
    st.caption("👉 단상자 양쪽 끝 위치(%)를 지정하세요.")
    c1, c2 = st.columns(2)
    with c1:
        p1_x = st.slider("1번 시작점 X (%)", 0.0, 100.0, 30.0, 0.5)
        p1_y = st.slider("1번 시작점 Y (%)", 0.0, 100.0, 50.0, 0.5)
    with c2:
        p2_x = st.slider("2번 끝점 X (%)", 0.0, 100.0, 70.0, 0.5)
        p2_y = st.slider("2번 끝점 Y (%)", 0.0, 100.0, 50.0, 0.5)

    x1, y1 = int(w_orig * p1_x / 100.0), int(h_orig * p1_y / 100.0)
    x2, y2 = int(w_orig * p2_x / 100.0), int(h_orig * p2_y / 100.0)

    dx_mm = abs(x2 - x1) * orig_px_to_mm
    dy_mm = abs(y2 - y1) * orig_px_to_mm

    cv2.line(draw_img, (x1, y1), (x2, y2), (0, 0, 255), 2)
    cv2.circle(draw_img, (x1, y1), 6, (255, 50, 50), -1)
    cv2.circle(draw_img, (x2, y2), 6, (50, 255, 50), -1)

    m1, m2 = st.columns(2)
    with m1:
        st.metric("↔️ 수평 가로 폭 (ΔX)", f\"{dx_mm:.1f} mm\")
        st.metric(\"↕️ 수직 세로 길이 (ΔY)\", f\"{dy_mm:.1f} mm\")
    with m2:
        st.info(f\"👉 **가로 가이드 세팅값:** **`{dx_mm + clr:.1f} mm`**\")
        st.info(f\"👉 **세로 가이드 세팅값:** **`{dy_mm + clr:.1f} mm`**\")

# 최종 검출 이미지 출력
st.image(cv2.cvtColor(draw_img, cv2.COLOR_BGR2RGB), caption=\"검출 결과 시각화\", use_container_width=True)
