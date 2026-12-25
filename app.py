import streamlit as st
import cv2
import numpy as np

st.set_page_config(page_title="외곽 자동 측정 v2.0", layout="centered")
st.title("📦 자재 외곽 자동 측정기 (v2.0)")

mk_mm = 40.0
clr = 1.5

up = st.file_uploader(
    "📷 자재 사진 업로드",
    type=["jpg", "png", "jpeg"]
)

if up is None:
    st.info("사진을 올려주세요.")
    st.stop()

file_bytes = np.asarray(bytearray(up.read()), dtype=np.uint8)
img = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
h, w = img.shape[:2]
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

# 마커 검출
ad = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
dp = cv2.aruco.DetectorParameters()
dp.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
det = cv2.aruco.ArucoDetector(ad, dp)
corners, ids, _ = det.detectMarkers(gray)

if ids is None or len(ids) < 4:
    cnt = 0 if ids is None else len(ids)
    st.error(f"⚠️ 마커 4개 필요 (현재: {cnt}개)")
    st.stop()

m_map = {}
for i, m_id in enumerate(ids.flatten()):
    c = corners[i][0]
    m_map[int(m_id)] = np.mean(c, axis=0)

chk = [0 in m_map, 1 in m_map, 2 in m_map, 3 in m_map]
if not all(chk):
    st.error("⚠️ 마커 0, 1, 2, 3번이 필요합니다.")
    st.stop()

# 탑뷰 평면 변환 (가로 800 x 세로 600)
src = np.float32([m_map[0], m_map[1], m_map[2], m_map[3]])
ww, wh = 800, 600
dst = np.float32([[0, 0], [ww, 0], [ww, wh], [0, wh]])

M = cv2.getPerspectiveTransform(src, dst)
warp = cv2.warpPerspective(img, M, (ww, wh))

# 1px당 mm 스케일
perims = [cv2.arcLength(c, True) for c in corners]
sc_mm = (mk_mm * 4.0) / np.mean(perims)
px_to_mm = (np.linalg.norm(m_map[0] - m_map[1]) * sc_mm) / float(ww)

st.success("✅ 마커 4개 인식 및 이미지 평면 보정 완료!")

# 자재 자동 분리 (조명 변화에 강한 Otsu 이진화 적용)
warp_gray = cv2.cvtColor(warp, cv2.COLOR_BGR2GRAY)
blur = cv2.GaussianBlur(warp_gray, (7, 7), 0)
_, thresh = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

# 가장자리 마진 노이즈 마스킹
pad = 30
thresh[:pad, :] = 0
thresh[-pad:, :] = 0
thresh[:, :pad] = 0
thresh[:, -pad:] = 0

k = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7))
thresh = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, k)
thresh = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, k)

cnts, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

if not cnts:
    st.warning("자재를 자동 탐지 중입니다. 아래 보정 이미지를 확인해 주세요.")
    st.image(cv2.cvtColor(warp, cv2.COLOR_BGR2RGB), use_container_width=True)
    st.stop()

c_max = max(cnts, key=cv2.contourArea)
area = cv2.contourArea(c_max)
peri = cv2.arcLength(c_max, True)

circ = 0.0
if peri > 0:
    circ = 4.0 * np.pi * (area / (peri * peri))

res_img = warp.copy()

st.markdown("---")
st.subheader("📏 자동 외곽 탐지 결과")

if circ > 0.78:
    # 원형 (접시/용기)
    (cx, cy), rad = cv2.minEnclosingCircle(c_max)
    dia = (rad * 2.0) * px_to_mm

    cv2.circle(res_img, (int(cx), int(cy)), int(rad), (0, 0, 255), 3)
    cv2.circle(res_img, (int(cx), int(cy)), 4, (255, 0, 0), -1)

    c1, c2 = st.columns(2)
    with c1:
        st.metric("자재 형태", "🔵 원형 (접시/용기)")
        st.metric("외경 지름 (Φ)", f"Φ {dia:.1f} mm")
    with c2:
        st.info(f"👉 **추천 카토너 가이드:** **`{dia + clr:.1f} mm`**")

else:
    # 사각 (케이스/단상자)
    rect = cv2.minAreaRect(c_max)
    box = np.int32(cv2.boxPoints(rect))

    d1 = rect[1][0] * px_to_mm
    d2 = rect[1][1] * px_to_mm
    w_mm = max(d1, d2)
    h_mm = min(d1, d2)

    cv2.drawContours(res_img, [box], 0, (0, 255, 0), 3)

    c1, c2 = st.columns(2)
    with c1:
        st.metric("자재 형태", "🟩 사각 (케이스/단상자)")
        st.metric("가로 폭", f"{w_mm:.1f} mm")
        st.metric("세로 길이", f"{h_mm:.1f} mm")
    with c2:
        st.info(f"👉 **가로 가이드 세팅:** **`{w_mm + clr:.1f} mm`**")
        st.info(f"👉 **세로 가이드 세팅:** **`{h_mm + clr:.1f} mm`**")

# 결과 이미지 화면 출력
st.image(
    cv2.cvtColor(res_img, cv2.COLOR_BGR2RGB),
    caption="자동 검출 결과 (빨강: 원형 / 초록: 사각)",
    use_container_width=True
)
