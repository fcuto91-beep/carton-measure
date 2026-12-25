import streamlit as st
import streamlit.components.v1 as cp

st.set_page_config(page_title="단상자 정밀 측정", layout="centered")

h = """<!DOCTYPE html><html><head>
<meta name="viewport" content="width=device-width,initial-scale=1,user-scalable=no">
<style>
body{font-family:sans-serif;margin:8px;background:#f9f9f9}
.c{background:#fff;padding:10px;border-radius:8px;box-shadow:0 1px 3px rgba(0,0,0,0.15);margin-bottom:8px}
#w{width:100%;overflow:auto;border:1px solid #aaa}
canvas{display:block;touch-action:none}
.zb{padding:6px 12px;margin:2px;background:#eee;border:1px solid #ccc;border-radius:4px;font-weight:bold}
.rb{width:100%;padding:10px;background:#d32f2f;color:#fff;border:none;border-radius:6px;font-weight:bold;margin-top:6px}
.res{background:#e3f2fd;border-left:5px solid #1976d2;padding:10px;margin-top:8px}
.v{font-size:20px;font-weight:bold;color:#d32f2f}
</style></head><body>
<div class="c">
  <b>📦 단상자 줌 & 터치 측정</b><br>
  <input type="file" id="f" accept="image/*" style="margin:6px 0;width:100%"><br>
  마커:<input type="number" id="m" value="40" style="width:40px">mm | 공차:<input type="number" id="cl" value="1.5" step="0.5" style="width:40px">mm
</div>
<div class="c" id="b" style="display:none">
  <div>🔍 <b>확대:</b>
    <button class="zb" onclick="z(1)">1배</button>
    <button class="zb" onclick="z(1.5)">1.5배</button>
    <button class="zb" onclick="z(2)">2배</button>
    <button class="zb" onclick="z(3)">3배</button>
  </div>
  <div style="font-size:12px;color:#555;margin:4px 0">1~2번: 마커 양끝 / 3~4번: 플랩 양끝</div>
  <div id="w"><canvas id="cv"></canvas></div>
  <button class="rb" onclick="rst()">🔄 다시 찍기</button>
  <div class="res" id="r" style="display:none">
    <div>가로(ΔX): <b id="tx">0</b> mm / 세로(ΔY): <b id="ty">0</b> mm</div>
    <div style="margin-top:4px">👉 <b>가이드 세팅:</b> <span class="v" id="tv">0</span> mm</div>
  </div>
</div>
<script>
let img=new Image(),pts=[],rt=null,zm=1;
const f=document.getElementById('f'),cv=document.getElementById('cv'),ctx=cv.getContext('2d');
f.onchange=e=>{
  const fl=e.target.files[0];if(!fl)return;
  const r=new FileReader();
  r.onload=ev=>{img.onload=()=>{document.getElementById('b').style.display='block';z(1);rst()};img.src=ev.target.result};
  r.readAsDataURL(fl);
};
function z(val){
  zm=val;if(!img.width)return;
  const tw=(document.getElementById('w').clientWidth||320)*zm;
  cv.width=tw;cv.height=img.height*(tw/img.width);
  drw();
}
function drw(){
  ctx.clearRect(0,0,cv.width,cv.height);
  ctx.drawImage(img,0,0,cv.width,cv.height);
  const sc=cv.width/img.width;
  for(let i=0;i<pts.length;i++){
    const x=pts[i].x*sc,y=pts[i].y*sc,col=(i<2)?'#00e676':'#ff1744';
    ctx.lineWidth=1.5;ctx.strokeStyle=col;
    ctx.beginPath();ctx.moveTo(x-8,y);ctx.lineTo(x+8,y);ctx.moveTo(x,y-8);ctx.lineTo(x,y+8);ctx.stroke();
    ctx.beginPath();ctx.arc(x,y,2,0,7);ctx.fillStyle='#fff';ctx.fill();
    if(i%2===1){
      ctx.beginPath();ctx.moveTo(pts[i-1].x*sc,pts[i-1].y*sc);ctx.lineTo(x,y);ctx.stroke();
    }
  }
}
cv.onpointerdown=e=>{
  if(pts.length>=4)return;
  const rc=cv.getBoundingClientRect(),sc=cv.width/img.width;
  pts.push({x:(e.clientX-rc.left)/sc,y:(e.clientY-rc.top)/sc});
  drw();
  const mk=parseFloat(document.getElementById('m').value)||40,clr=parseFloat(document.getElementById('cl').value)||1.5;
  if(pts.length===2){
    rt=mk/Math.hypot(pts[1].x-pts[0].x,pts[1].y-pts[0].y);
    alert('기준 완료! 이제 단상자 양 끝 두 점을 찍으세요.');
  }else if(pts.length===4){
    const dx=Math.abs(pts[3].x-pts[2].x)*rt,dy=Math.abs(pts[3].y-pts[2].y)*rt;
    document.getElementById('tx').innerText=dx.toFixed(1);
    document.getElementById('ty').innerText=dy.toFixed(1);
    document.getElementById('tv').innerText=(dx+clr).toFixed(1);
    document.getElementById('r').style.display='block';
  }
};
function rst(){pts=[];rt=null;document.getElementById('r').style.display='none';drw()}
</script></body></html>"""

cp.html(h, height=950, scrolling=True)
