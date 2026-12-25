import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="단상자 터치 측정기", layout="centered")

html_code = """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">
<style>
  body { font-family: sans-serif; margin: 8px; background: #fafafa; }
  .card { background: #fff; padding: 12px; border-radius: 8px; box-shadow: 0 1px 4px rgba(0,0,0,0.15); margin-bottom: 10px; }
  #cvs-wrap { position: relative; width: 100%; border: 1px solid #bbb; border-radius: 4px; overflow: hidden; }
  canvas { display: block; width: 100%; height: auto; touch-action: none; }
  .btn { width: 100%; padding: 12px; background: #d32f2f; color: #fff; border: none; border-radius: 6px; font-weight: bold; font-size: 15px; margin-top: 8px; }
  .res-box { background: #e8f4fd; border-left: 5px solid #1976d2; padding: 10px; margin-top: 10px; border-radius: 4px; font-size: 15px; }
  .big-num { font-size: 22px; font-weight: bold; color: #c62828; }
</style>
</head>
<body>

<div class="card">
  <h3 style="margin:4px 0 8px 0;">📦 단상자 터치 측정기</h3>
  <input type="file" id="imgIn" accept="image/*" style="width:100%; margin-bottom:8px;">
  <div style="font-size:13px;">
    마커 크기: <input type="number" id="mkMm" value="40" style="width:50px;"> mm |
    공차: <input type="number" id="clrMm" value="1.5" step="0.5" style="width:45px;"> mm
  </div>
</div>

<div class="card" id="actCard" style="display:none;">
  <div style="font-size:13px; color:#333; margin-bottom:6px;">
    1️⃣ <b>1~2번 터치</b>: 모서리 마커 한 변의 양 끝점<br>
    2️⃣ <b>3~4번 터치</b>: 측정할 단상자 플랩의 양 끝점
  </div>
  <div id="cvs-wrap">
    <canvas id="mainCvs"></canvas>
  </div>
  <button class="btn" onclick="resetAll()">🔄 다시 찍기</button>

  <div class="res-box" id="resCard" style="display:none;">
    <div>가로 실측 폭(ΔX): <b id="dxTxt">0</b> mm</div>
    <div>세로 실측 길이(ΔY): <b id="dyTxt">0</b> mm</div>
    <div style="margin-top:6px;">👉 <b>가로 가이드 세팅값:</b> <span class="big-num" id="gVal">0</span> mm</div>
  </div>
</div>

<script>
const imgIn = document.getElementById('imgIn');
const cvs = document.getElementById('mainCvs');
const ctx = cvs.getContext('2d');
const actCard = document.getElementById('actCard');
const resCard = document.getElementById('resCard');

let img = new Image();
let pts = [];
let pxRatio = null;

imgIn.onchange = function(e) {
  const f = e.target.files[0];
  if (!f) return;
  const r = new FileReader();
  r.onload = function(ev) {
    img.onload = function() {
      cvs.width = img.width;
      cvs.height = img.height;
      actCard.style.display = 'block';
      resetAll();
    };
    img.src = ev.target.result;
  };
  r.readAsDataURL(f);
};

function drawScene() {
  ctx.clearRect(0, 0, cvs.width, cvs.height);
  ctx.drawImage(img, 0, 0);

  for (let i = 0; i < pts.length; i++) {
    ctx.beginPath();
    ctx.arc(pts[i].x, pts[i].y, cvs.width / 60, 0, Math.PI * 2);
    ctx.fillStyle = (i < 2) ? '#00e676' : '#ff1744';
    ctx.fill();
    ctx.lineWidth = 3;
    ctx.strokeStyle = '#ffffff';
    ctx.stroke();

    if (i % 2 === 1) {
      ctx.beginPath();
      ctx.moveTo(pts[i - 1].x, pts[i - 1].y);
      ctx.lineTo(pts[i].x, pts[i].y);
      ctx.strokeStyle = (i === 1) ? '#00e676' : '#ff1744';
      ctx.lineWidth = Math.max(4, cvs.width / 150);
      ctx.stroke();
    }
  }
}

cvs.addEventListener('pointerdown', function(e) {
  if (pts.length >= 4) return;
  const rect = cvs.getBoundingClientRect();
  const rx = cvs.width / rect.width;
  const ry = cvs.height / rect.height;

  const clickX = (e.clientX - rect.left) * rx;
  const clickY = (e.clientY - rect.top) * ry;

  pts.push({ x: clickX, y: clickY });
  drawScene();

  const mkSize = parseFloat(document.getElementById('mkMm').value) || 40.0;
  const clr = parseFloat(document.getElementById('clrMm').value) || 1.5;

  if (pts.length === 2) {
    const d = Math.hypot(pts[1].x - pts[0].x, pts[1].y - pts[0].y);
    pxRatio = mkSize / d;
    alert("마커 기준 설정 완료! 이제 측정할 단상자 양 끝 두 점을 터치하세요.");
  } else if (pts.length === 4) {
    const dx = Math.abs(pts[3].x - pts[2].x) * pxRatio;
    const dy = Math.abs(pts[3].y - pts[2].y) * pxRatio;

    document.getElementById('dxTxt').innerText = dx.toFixed(1);
    document.getElementById('dyTxt').innerText = dy.toFixed(1);
    document.getElementById('gVal').innerText = (dx + clr).toFixed(1);
    resCard.style.display = 'block';
  }
});

function resetAll() {
  pts = [];
  pxRatio = null;
  resCard.style.display = 'none';
  drawScene();
}
</script>
</body>
</html>
"""

components.html(html_code, height=950, scrolling=True)
