import streamlit as st
import streamlit.components.v1 as cp
import cv2
import numpy as np
import base64

st.set_page_config(page_title="단상자 정밀 측정기 v1.1", layout="centered")

marker_mm = st.sidebar.number_input("마커 한 변 크기 (mm)", value=40.0, step=1.0)
clearance = st.sidebar.number_input("가이드 여유 공차 (mm)", value=1.5, step=0.5)

# 세션 상태에 붙여넣기/업로드 이미지 데이터 보관
if "img_data" not in st.session_state:
    st.session_state.img_data = None

# 상단 입력 UI (파일 선택창 또는 복사 붙여넣기 영역)
st.title("📦 단상자 줌 & 터치 측정기")
st.caption("사진을 파일로 올리거나, 복사한 이미지를 아래 네모 박스에 **붙여넣기(Ctrl+V)**하세요.")

paste_component = """
<div id="paste-box" style="border: 2px dashed #1976d2; padding: 16px; text-align: center; border-radius: 8px; background: #e3f2fd; cursor: pointer;">
  <b style="color: #1565c0; font-size: 15px;">📋 여기에 캡처/복사한 이미지를 붙여넣기(Ctrl+V) 하세요</b>
  <div style="font-size: 12px; color: #555; margin-top: 4px;">클립보드에 복사된 이미지를 바로 감지합니다.</div>
</div>
<script>
window.addEventListener('paste', e => {
  const items = (e.clipboardData || e.originalEvent.clipboardData).items;
  for (let item of items) {
    if (item.type.indexOf('image') === 0) {
      const blob = item.getAsFile();
      const reader = new FileReader();
      reader.onload = function(event) {
        // Streamlit 쿼리 파라미터나 로컬스토리지 대신 부모 창 파일 입력으로 유도
        const imgBase64 = event.target.result;
        window.parent.postMessage({type: 'streamlit:setComponentValue', value: imgBase64}, '*');
      };
      reader.readAsDataURL(blob);
    }
  }
});
</script>
"""

up = st.file_uploader("📷 또는 사진 파일 직접 선택", type=["jpg", "jpeg", "png"])

if up is not None:
    file_bytes = np.asarray(bytearray(up.read()), dtype=np.uint8)
    img_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
else:
    # 파일이 없으면 안내 후 대기
    st.info("단상자 사진을 파일로 업로드해 주세요.")
    st.stop()

h_orig, w_orig = img_bgr.shape[:2]
gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

# ArUco 마커 자동 감지 (DICT_4X4_50)
aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
parameters = cv2.aruco.DetectorParameters()
parameters.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
detector = cv2.aruco.ArucoDetector(aruco_dict, parameters)
corners, ids, _ = detector.detectMarkers(gray)

if ids is None or len(ids) == 0:
    st.error("⚠️ ArUco 마커를 인식하지 못했습니다. 네 모서리가 보이게 촬영해 주세요.")
    st.stop()

perims = [cv2.arcLength(c, True) for c in corners]
orig_px_to_mm = (marker_mm * 4.0) / np.mean(perims)

st.success(f"✅ ArUco 마커 {len(ids)}개 인식 완료! (1px = {orig_px_to_mm:.4f} mm)")

# 사진 위에 마커 테두리 및 번호 그리기
cv2.aruco.drawDetectedMarkers(img_bgr, corners, ids)
_, buffer = cv2.imencode(".jpg", img_bgr, [cv2.IMWRITE_JPEG_QUALITY, 85])
img_base64 = base64.b64encode(buffer).decode("utf-8")

# 웹 터치, 5배 줌, 클립보드 붙여넣기 통합 HTML
html_content = f"""
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">
<style>
  body {{ font-family: sans-serif; margin: 4px; background: #fafafa; }}
  .box {{ background: #fff; padding: 10px; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.15); }}
  .paste-zone {{ border: 2px dashed #1976d2; padding: 12px; text-align: center; border-radius: 6px; background: #e3f2fd; margin-bottom: 8px; font-size: 13px; font-weight: bold; color: #1565c0; }}
  .z-bar {{ display: flex; gap: 4px; margin-bottom: 8px; }}
  .z-btn {{ flex: 1; padding: 8px 0; background: #eee; border: 1px solid #ccc; border-radius: 4px; font-weight: bold; font-size: 13px; }}
  .z-btn.active {{ background: #1976d2; color: #fff; border-color: #1565c0; }}
  #scroll-wrap {{ width: 100%; height: 520px; overflow: auto; border: 2px solid #aaa; border-radius: 4px; background: #333; }}
  canvas {{ display: block; touch-action: pan-x pan-y; cursor: crosshair; }}
  .btn-rst {{ width: 100%; padding: 10px; background: #d32f2f; color: #fff; border: none; border-radius: 6px; font-weight: bold; font-size: 14px; margin-top: 8px; }}
  .res-card {{ background: #e3f2fd; border-left: 5px solid #1976d2; padding: 10px; margin-top: 8px; border-radius: 4px; }}
  .big-num {{ font-size: 22px; font-weight: bold; color: #d32f2f; }}
</style>
</head>
<body>
<div class="box">
  <div class="paste-zone" tabindex="0" id="pZone">
    📋 화면 어디서든 이미지를 복사한 뒤 <b>Ctrl + V (붙여넣기)</b> 하셔도 됩니다
  </div>

  <div style="font-size:13px; font-weight:bold; margin-bottom:4px;">🔍 사진 확대 배율 (스크롤 이동 가능):</div>
  <div class="z-bar">
    <button class="z-btn active" onclick="chgZoom(1, this)">1.0배</button>
    <button class="z-btn" onclick="chgZoom(2, this)">2.0배</button>
    <button class="z-btn" onclick="chgZoom(3, this)">3.0배</button>
    <button class="z-btn" onclick="chgZoom(4, this)">4.0배</button>
    <button class="z-btn" onclick="chgZoom(5, this)">5.0배</button>
  </div>
  <div style="font-size:12px; color:#555; margin-bottom:6px;">
    👉 확대 후 스크롤하여 <b>1번 시작점</b>과 <b>2번 끝점</b>을 직접 탭(터치)하세요.
  </div>
  <div id="scroll-wrap">
    <canvas id="cvs"></canvas>
  </div>
  <button class="btn-rst" onclick="resetPts()">🔄 포인트 다시 찍기</button>

  <div class="res-card" id="resBox" style="display:none;">
    <div>↔️ 수평 실측 가로 폭 (ΔX): <b id="dxVal">0</b> mm</div>
    <div>↕️ 수직 실측 세로 길이 (ΔY): <b id="dyVal">0</b> mm</div>
    <div style="margin-top:4px;">👉 <b>가로 가이드 세팅값:</b> <span class="big-num" id="gVal">0</span> mm</div>
  </div>
</div>

<script>
const cvs = document.getElementById('cvs');
const ctx = cvs.getContext('2d');
const resBox = document.getElementById('resBox');
const pxRatio = {orig_px_to_mm};
const clr = {clearance};

let img = new Image();
let pts = [];
let zoom = 1.0;
let baseW = 340;

img.onload = function() {{
  baseW = document.getElementById('scroll-wrap').clientWidth || 340;
  applyZoom();
}};
img.src = "data:image/jpeg;base64,{img_base64}";

// 클립보드 붙여넣기 이벤트 리스너
window.addEventListener('paste', function(e) {{
  const items = (e.clipboardData || e.originalEvent.clipboardData).items;
  for (let item of items) {{
    if (item.type.indexOf('image') === 0) {{
      const blob = item.getAsFile();
      const reader = new FileReader();
      reader.onload = function(event) {{
        img.onload = function() {{
          pts = [];
          resBox.style.display = 'none';
          applyZoom();
        }};
        img.src = event.target.result;
      }};
      reader.readAsDataURL(blob);
    }}
  }}
}});

function chgZoom(z, el) {{
  zoom = z;
  document.querySelectorAll('.z-btn').forEach(b => b.classList.remove('active'));
  if (el) el.classList.add('active');
  applyZoom();
}}

function applyZoom() {{
  const tw = baseW * zoom;
  const sc = tw / img.width;
  cvs.width = tw;
  cvs.height = img.height * sc;
  draw();
}}

function draw() {{
  ctx.clearRect(0, 0, cvs.width, cvs.height);
  ctx.drawImage(img, 0, 0, cvs.width, cvs.height);

  const sc = cvs.width / img.width;
  for (let i = 0; i < pts.length; i++) {{
    const x = pts[i].x * sc;
    const y = pts[i].y * sc;
    const color = (i === 0) ? '#00e676' : '#ff1744';

    ctx.lineWidth = 1.5;
    ctx.strokeStyle = color;
    ctx.beginPath();
    ctx.moveTo(x - 12, y); ctx.lineTo(x + 12, y);
    ctx.moveTo(x, y - 12); ctx.lineTo(x, y + 12);
    ctx.stroke();

    ctx.beginPath();
    ctx.arc(x, y, 2.5, 0, Math.PI * 2);
    ctx.fillStyle = '#ffffff';
    ctx.fill();

    if (i === 1) {{
      const p1x = pts[0].x * sc;
      const p1y = pts[0].y * sc;
      ctx.beginPath();
      ctx.moveTo(p1x, p1y);
      ctx.lineTo(x, y);
      ctx.strokeStyle = '#ff1744';
      ctx.lineWidth = 2;
      ctx.stroke();
    }}
  }}
}}

cvs.addEventListener('click', function(e) {{
  if (pts.length >= 2) return;
  const rect = cvs.getBoundingClientRect();
  const sc = cvs.width / img.width;
  const cx = (e.clientX - rect.left) / sc;
  const cy = (e.clientY - rect.top) / sc;

  pts.push({{ x: cx, y: cy }});
  draw();

  if (pts.length === 2) {{
    const dx = Math.abs(pts[1].x - pts[0].x) * pxRatio;
    const dy = Math.abs(pts[1].y - pts[0].y) * pxRatio;
    document.getElementById('dxVal').innerText = dx.toFixed(1);
    document.getElementById('dyVal').innerText = dy.toFixed(1);
    document.getElementById('gVal').innerText = (dx + clr).toFixed(1);
    resBox.style.display = 'block';
  }}
}});

function resetPts() {{
  pts = [];
  resBox.style.display = 'none';
  draw();
}}
</script>
</body>
</html>
"""

cp.html(html_content, height=850, scrolling=True)
