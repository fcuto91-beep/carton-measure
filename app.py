import streamlit as st
import cv2
import numpy as np

st.title("📦 단상자 정밀 측정")

mm_val = 40.0
clr = 1.5

up = st.file_uploader(
    "사진 업로드",
    type=["jpg", "png"]
)

if up is None:
    st.info("사진을 올려주세요.")
    st.stop()

b = np.asarray(
    bytearray(up.read()),
    dtype=np.uint8
)
img = cv2.imdecode(
    b,
    cv2.IMREAD_COLOR
)
h, w = img.shape[:2]
gray = cv2.cvtColor(
    img,
    cv2.COLOR_BGR2GRAY
)

ad = cv2.aruco.getPredefinedDictionary(
    cv2.aruco.DICT_4X4_50
)
dp = cv2.aruco.DetectorParameters()
det = cv2.aruco.ArucoDetector(ad, dp)
c, ids, _ = det.detectMarkers(gray)

if ids is None:
    st.error("마커 미인식")
    st.stop()

perim = [
    cv2.arcLength(i, True)
    for i in c
]
px_mm = (mm_val * 4.0) / np.mean(perim)
st.success(f"마커 {len(ids)}개 인식 완료")

st.write("---")
st.write("📍 위치 맞추기 (%)")

c1, c2 = st.columns(2)
with c1:
    x1_p = st.number_input(
        "1번 X%", 0.0, 100.0, 30.0, 0.5
    )
    y1_p = st.number_input(
        "1번 Y%", 0.0, 100.0, 50.0, 0.5
    )
with c2:
    x2_p = st.number_input(
        "2번 X%", 0.0, 100.0, 70.0, 0.5
    )
    y2_p = st.number_input(
        "2번 Y%", 0.0, 100.0, 50.0, 0.5
    )

p1 = (
    int(w * x1_p / 100.0),
    int(h * y1_p / 100.0)
)
p2 = (
    int(w * x2_p / 100.0),
    int(h * y2_p / 100.0)
)

dx = abs(p2[0] - p1[0]) * px_mm
dy = abs(p2[1] - p1[1]) * px_mm

st.write("---")
st.metric("가로 실측 폭", f"{dx:.1f} mm")
st.info(f"👉 가로 세팅값: {dx + clr:.1f} mm")
st.metric("세로 실측 길이", f"{dy:.1f} mm")
st.info(f"👉 세로 세팅값: {dy + clr:.1f} mm")

# 이미지 표시
out = img.copy()
cv2.aruco.drawDetectedMarkers(
    out, c, ids
)
cv2.circle(out, p1, 15, (255, 0, 0), -1)
cv2.circle(out, p2, 15, (0, 255, 0), -1)
cv2.line(out, p1, p2, (0, 0, 255), 4)

rgb = cv2.cvtColor(
    out,
    cv2.COLOR_BGR2RGB
)
st.image(
    rgb,
    caption="파란점: 1번 / 초록점: 2번",
    use_container_width=True
)
