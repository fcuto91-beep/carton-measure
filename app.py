import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="단상자 정밀 터치 측정기", layout="centered")

html_code = """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">
<style>
  body { font-family: sans-serif; margin: 8px; background: #fafafa; }
  .card { background: #fff; padding: 12px; border-radius: 8px; box-shadow: 0 1px 4px rgba(0,0,0,0.15); margin-bottom: 10px; }
  #cvs-wrap { position: relative; width: 100%; border: 1px solid #bbb; border-radius: 4px; overflow: auto; -webkit-overflow-scrolling: touch; }
  canvas { display: block; touch-action: none; }
  .btn-row { display: flex; gap: 6px; margin: 8px 0; }
  .z-btn { flex: 1; padding: 8px 0; background: #eee; border: 1px solid #ccc; border-radius: 4px; font-weight: bold; font-size: 13px; }
  .z-btn.active { background: #1976d2; color: #fff; border-color: #1565c0; }
  .btn-reset { width: 100%; padding: 10px; background: #d32f2f; color: #fff; border: none; border-radius: 6px; font-weight: bold; font-size: 14px; margin-top: 8px; }
  .res-box { background: #e8f4fd; border-left: 5px solid #1976d2; padding: 10px; margin-top: 10px; border-radius: 4px; font-size: 15px; }
  .big-num { font-size: 22px; font-weight: bold; color: #c62828; }
</style>
</head>
<body>

<div class="card
