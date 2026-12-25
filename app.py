import streamlit as st
import streamlit.components.v1 as components
import json

st.set_page_config(page_title="단상자 원터치 정밀 측정기", layout="centered")

html_code = """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">
<style>
  body { font-family: -apple-system, sans-serif; margin: 10px; background: #f8f9fa; }
  h2 { font-size: 18px; margin-bottom: 8px; color: #333; }
  .box { background: white; padding: 12px; border-radius: 8px; box-shadow: 0 1px 4px rgba(0,0,0,0.1); margin-bottom: 12px; }
  #canvas-container { position: relative; width: 100%; max-width: 450px; margin: 0 auto; overflow: hidden; border: 2px solid #ccc; border-radius: 6px; }
  canvas { display: block; width: 100%; height: auto; touch-action: none; }
  .btn { width: 100%; padding: 10px; background: #ff4b4b; color: white; border: none; border-radius: 6px; font-size: 15px; font-weight: bold; margin-top: 8px; }
  .btn:active { background: #d43b3b; }
  .result-card { background: #e8f4fd; border-left: 5px solid #1e88e5; padding: 10px; margin-top: 10px; border-radius: 4px; }
  .res-val { font-size: 20px; font-weight: bold; color: #1565c0; }
  .guide-val { font-size: 22px; font-weight: bold; color: #d32f2f; }
  label { font-size: 14px; font-weight: bold; }
  input[type="file"] { margin-top: 5px; width: 100%; }
</style>
</head>
<body>

<div class="box">
  <h2>📷 1. 단상자 사진 선택</h2>
  <input type="file" id="fileInput" accept="image/*">
  <div style="margin-top: 8px;">
    <label>마커 실제 한 변 크기: </label>
    <input type="number" id="markerSize" value="40" style="width: 50px; padding: 4px;"> mm
    <span style="margin-left: 10px;"><label>여유 공차: </label>
    <input type="number" id="clearance" value="1.5" step="0.5" style="width: 45px; padding: 4px;"> mm</span>
  </div>
</div>

<div class="box" id="workArea" style="display:none;">
  <h2>👆 2. 사진 위를 직접 터치하세요</h2>
  <div style="color: #666; font-size: 13px; margin-bottom: 6px;">
    • <b>첫 번째 2번 터치</b>: 마커 한 변의 양 끝점 (비율 자동 측정)<br>
    • <b>그 다음 2번 터치</b>: 측정할 단상
