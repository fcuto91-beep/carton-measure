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
    st.info("커팅 매트 위에 케이스나 원형 용기를 두고 찍은 사진을 올려주세요.")
    st.stop()

file_bytes = np.asarray(bytearray(up.read()), dtype=np.uint8)
img = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
h, w = img.shape[:2]
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

# 마커 자동 검출
ad = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
dp = cv2.aruco.DetectorParameters()
dp.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
det = cv2.aruco.ArucoDetector(ad, dp)
corners, ids, _ = det.detectMarkers(gray)

if ids is None or len(ids) < 4:
    cnt = 0 if ids is None else len(ids)
    st.error(f"⚠️ 마커 4개가 모두 필요합니다. (현재: {cnt}개)")
    st.stop()

# 마커 중심점 수집
m_map = {}
for i, m_id in enumerate(ids.flatten()):
    c = corners[i][0]
    m_map[int(m_id)] = np.mean(c, axis=0)

chk = [0 in m_map, 1 in m_map, 2 in m_map, 3 in m_map]
if not all(chk):
    st.error("⚠️ 마커 0, 1, 2, 3번이 각각 1개씩 필요합니다.")
    st.stop()

# 4개 마커 기준 탑뷰(평면) 보정
src = np.float32([
    m_map[0],
    m_map[1],
    m_map[2],
    m_map[3]
])
ww = 800
wh = 600
dst = np.float32([
    [0, 0],
    [ww, 0],
    [ww, wh],
    [0, wh]
])

M = cv2.getPerspectiveTransform(src, dst)
warp = cv2.warpPerspective(img, M, (ww, wh))

# 1px당 mm 스케일 계산
perims = [cv2.arcLength(c, True) for c in corners]
sc_mm = (mk_mm * 4.0) / np.mean(perims)
px_to_mm = (np.linalg.norm(m_map[0] - m_map[1]) * sc_mm) / float(ww)

st.success("✅ 마커 4개 인식 및 이미지 평면 보정 완료!")

# 초록 매트 배경 제거 (자재 영역 추출)
hsv = cv2.cvtColor(warp, cv2.COLOR_BGR2HSV)
l_green = np.array([35, 25, 25])
u_green = np.array([85, 255, 255])
g_mask = cv2.inRange(hsv, l_green, u_green)

# 초록색이 아닌 자재 마스크
obj_mask = cv2.bitwise_not(g_mask)

# 테두리 노이즈 제거
pad = 20
obj_mask[:pad, :] = 0
obj_mask[-pad:, :] = 0
obj_mask[:, :pad] = 0
obj_mask[:, -pad:] = 0

k = cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9))
obj_mask = cv2.morphologyEx(obj_mask, cv2.MORPH_OPEN, k)
obj_mask = cv2.morphologyEx(obj_mask, cv2.MORPH_CLOSE, k)

cnts, _ = cv2.findContours(obj_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
if not cnts:
    st.error("⚠️ 매트 위에서 자재를 찾지 못했습니다.")
    st.stop()

c_max = max(cnts, key=cv2.contourArea)
area = cv2.contourArea
