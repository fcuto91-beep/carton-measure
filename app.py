import streamlit as st
import cv2
import numpy as np

st.set_page_config(
    page_title="측정기",
    layout="centered"
)
st.title("📦 단상자/접시 측정기")

mk_mm = 40.0
clr = 1.5

mode = st.radio(
    "형태",
    ["원형", "사각"],
    horizontal=True
)

up = st.file_uploader(
    "사진 업로드",
    type=["jpg", "png", "jpeg"]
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
det = cv2.aruco.ArucoDetector(
    ad,
    dp
)
c, ids, _ = det.detectMarkers(
    gray
)

if ids is None:
    st.error("마커 미인식")
    st.stop()

perim = [
    cv2.arcLength(i, True)
    for i in c
]
px_mm = (mk_mm * 4.0) / np.mean(perim)
st.success(f"마커 {len(ids)}개 완료")

out = img.copy()
cv2.aruco.drawDetectedMarkers(
    out,
    c,
    ids
)

st.write("---")
st.subheader("📏 측정 결과")

if mode == "원형":
    c1, c2 = st.columns(2)
    with c1:
        cx_p = st.number_input(
            "중심 X%",
            0.0,
            100.0,
            50.0,
            1.0
        )
    with c2:
        cy_p = st.number_input(
            "중심 Y%",
            0.0,
            100.0,
            50.0,
            1.0
        )

    cx = int(w * cx_p / 100.0)
    cy = int(h * cy_p / 100.0)

    found = []
    max_r = int(min(w, h) * 0.45)
    bg = cv2.GaussianBlur(
        gray,
        (5, 5),
        0
    )

    for a in range(0, 360, 15):
        rad = np.deg2rad(a)
        co = np.cos(rad)
        si = np.sin(rad)
        pv = None
        for r in range(15, max_r, 2):
            px = int(cx + r * co)
            py = int(cy + r * si)
            if px < 0 or px >= w or py < 0 or py >= h:
                break
            v = float(bg[py, px])
            if pv is not None:
                if abs(v - pv) > 18:
                    found.append(r)
                    break
            pv = v

    if len(found) >= 6:
        avg_r = np.median(found)
        dia = avg_r * 2.0 * px_mm
        cv2.circle(
            out,
            (cx, cy),
            int(avg_r),
            (0, 0, 255),
            4
        )
        cv2.circle(
            out,
            (cx, cy),
            6,
            (0, 255, 0),
            -1
        )
        st.metric(
            "외경 지름 (Φ)",
            f"Φ {dia:.1f} mm"
        )
        st.info(
            f"👉 추천 가이드 폭: {dia + clr:.1f} mm"
        )
    else:
        cv2.circle(
            out,
            (cx, cy),
            6,
            (0, 255, 0),
            -1
        )
        st.warning("외곽선 탐색 중 (중심점을 맞춰주세요)")

else:
    c1, c2 = st.columns(2)
    with c1:
        x1_p = st.number_input(
            "1번 X%",
            0.0,
            100.0,
            30.0,
            0.5
        )
        y1_p = st.number_input(
            "1번 Y%",
            0.0,
            100.0,
            50.0,
            0.5
        )
    with c2:
        x2_p = st.number_input(
            "2번 X%",
            0.0,
            100.0,
            70.0,
            0.5
        )
