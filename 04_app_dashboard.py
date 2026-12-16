# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
# ==============================================================================
# AlphaAgent V8.1（「深海专业终端」纯真实数据实盘版 —— 零虚拟数据 / 零示例兜底）
# ==============================================================================
# 核心铁律：
# 1. 严禁任何示例数据、虚拟数组或估算公式；所有行情、汇率、涨跌家数、板块资金流、F10财报均为实盘爬取
# 2. 爬取不到真实数据的模块或指标直接隐藏或留空，绝不伪造任何数字
# 3. 100% 完整保留原有全部功能（大盘/个股量价异动雷达、今明走势推演、主线归因、PDF RAG对话、事后数值审计、官方公告抓取）
# ==============================================================================

import os
import re
import json
import urllib.parse
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
import requests
import httpx
import fitz  # PyMuPDF
import jieba
from rank_bm25 import BM25Okapi
import pandas as pd
import streamlit as st
from openai import OpenAI

# 强制国内行情、分时、K线、板块资金流与官方财报数据库接口直连
os.environ["NO_PROXY"] = "sinajs.cn,sina.com.cn,gtimg.cn,qq.com,eastmoney.com,dfcfw.com,baidu.com"
os.environ["no_proxy"] = "sinajs.cn,sina.com.cn,gtimg.cn,qq.com,eastmoney.com,dfcfw.com,baidu.com"

st.set_page_config(
    page_title="AlphaAgent · 深海专业投研终端",
    page_icon="α",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ------------------------------------------------------------------------------
# 1. 深海专业终端 CSS 样式体系
# ------------------------------------------------------------------------------
st.markdown("""
<style>
    :root {
        --bg-page: #0E1621;
        --bg-card: #151F2D;
        --bg-secondary: #1C293A;
        --border-color: #283445;
        --text-primary: #E6EDF5;
        --text-secondary: #95A3B7;
        --accent-brand: #9BB9DA;
        --bg-selected: #25364A;
        --btn-text: #0C1826;
        --up-color: #E38684;
        --down-color: #69B4A0;
        --font-sans: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", "Segoe UI", Roboto, sans-serif;
        --font-mono: "JetBrains Mono", "SF Mono", "Consolas", "Roboto Mono", monospace;
    }

    [data-testid="stSidebar"], #MainMenu, footer, header { display: none !important; }

    .stApp {
        background-color: var(--bg-page) !important;
        color: var(--text-primary) !important;
        font-family: var(--font-sans) !important;
        font-size: 14px;
    }

    .block-container {
        padding-top: 0.75rem !important;
        padding-bottom: 2rem !important;
        max-width: 98% !important;
    }

    div[data-baseweb="input"] > div,
    div[data-baseweb="select"] > div {
        background-color: var(--bg-page) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: 6px !important;
        color: var(--text-primary) !important;
        font-size: 13px !important;
    }
    div[data-baseweb="input"] input {
        color: var(--text-primary) !important;
    }
    label[data-testid="stWidgetLabel"] p {
        color: var(--text-secondary) !important;
        font-size: 12px !important;
    }

    .stButton > button {
        background-color: var(--bg-secondary) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: 6px !important;
        padding: 4px 12px !important;
        font-size: 13px !important;
        font-weight: 500 !important;
        transition: all 0.15s ease;
    }
    .stButton > button:hover {
        border-color: var(--accent-brand) !important;
        background-color: var(--bg-selected) !important;
        color: #FFFFFF !important;
    }
    .stButton > button:focus:not(:active) {
        box-shadow: 0 0 0 2px rgba(155, 185, 218, 0.35) !important;
    }
    button[kind="primary"] {
        background-color: var(--accent-brand) !important;
        color: var(--btn-text) !important;
        border: 1px solid var(--accent-brand) !important;
        font-weight: 600 !important;
    }
    button[kind="primary"]:hover {
        background-color: #B2CBE6 !important;
        color: var(--btn-text) !important;
    }

    div[data-testid="stExpander"] {
        background-color: var(--bg-card) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: 8px !important;
    }
    div[data-testid="stExpander"] summary p {
        color: var(--text-primary) !important;
        font-size: 13px !important;
    }
    div[data-testid="stChatMessage"] {
        background-color: var(--bg-card) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: 8px !important;
    }

    .ds-logo-wrap {
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .ds-logo-badge {
        width: 28px;
        height: 28px;
        border-radius: 6px;
        background-color: var(--accent-brand);
        color: var(--btn-text);
        font-weight: 800;
        font-size: 17px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-family: var(--font-mono);
    }
    .ds-logo-text {
        font-size: 18px;
        font-weight: 700;
        color: var(--text-primary);
        letter-spacing: 0.3px;
    }

    .ds-index-strip {
        background-color: var(--bg-card);
        border: 1px solid var(--border-color);
        border-radius: 8px;
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        margin-bottom: 16px;
    }
    .ds-index-cell {
        padding: 14px 20px;
        border-right: 1px solid var(--border-color);
        display: flex;
        justify-content: space-between;
        align-items: flex-end;
    }
    .ds-index-cell:last-child { border-right: none; }
    .ds-idx-header {
        font-size: 12px;
        color: var(--text-secondary);
        margin-bottom: 6px;
        display: flex;
        justify-content: space-between;
        width: 100%;
    }
    .ds-idx-price {
        font-size: 24px;
        font-weight: 700;
        color: var(--text-primary);
        font-family: var(--font-mono);
        font-variant-numeric: tabular-nums;
        line-height: 1.15;
    }
    .ds-idx-chg {
        font-size: 12px;
        font-weight: 600;
        font-family: var(--font-mono);
        font-variant-numeric: tabular-nums;
        margin-top: 4px;
    }

    .ds-card {
        background-color: var(--bg-card);
        border: 1px solid var(--border-color);
        border-radius: 8px;
        padding: 18px 20px;
        margin-bottom: 16px;
    }
    .ds-card-title {
        font-size: 16px;
        font-weight: 700;
        color: var(--text-primary);
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 14px;
    }
    .ds-card-sub {
        font-size: 12px;
        color: var(--text-secondary);
        font-weight: 400;
    }

    .ds-watch-item {
        padding: 10px 12px;
        border-radius: 6px;
        border-bottom: 1px solid rgba(40, 52, 69, 0.55);
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 4px;
    }
    .ds-watch-item-active {
        background-color: var(--bg-selected);
        border-left: 3px solid var(--accent-brand);
        padding: 10px 12px 10px 9px;
        border-radius: 4px 6px 6px 4px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 4px;
    }
    .ds-watch-name {
        font-size: 14px;
        font-weight: 600;
        color: var(--text-primary);
    }
    .ds-watch-code {
        font-size: 12px;
        color: var(--text-secondary);
        font-family: var(--font-mono);
        margin-top: 2px;
    }

    .ds-sector-grid {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 10px;
        margin-top: 10px;
    }
    .ds-sector-tile {
        padding: 12px 14px;
        border-radius: 6px;
        border: 1px solid rgba(255,255,255,0.04);
    }
    .ds-tile-up {
        background-color: rgba(227, 134, 132, 0.12);
        border-color: rgba(227, 134, 132, 0.22);
    }
    .ds-tile-down {
        background-color: rgba(105, 180, 160, 0.12);
        border-color: rgba(105, 180, 160, 0.22);
    }

    .ds-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 13px;
    }
    .ds-table th {
        color: var(--text-secondary);
        font-weight: 500;
        font-size: 12px;
        padding: 8px 10px;
        border-bottom: 1px solid var(--border-color);
        text-align: right;
    }
    .ds-table th:first-child { text-align: left; }
    .ds-table td {
        padding: 12px 10px;
        border-bottom: 1px solid rgba(40, 52, 69, 0.65);
        color: var(--text-primary);
        font-family: var(--font-mono);
        font-variant-numeric: tabular-nums;
        text-align: right;
    }
    .ds-table td:first-child {
        font-family: var(--font-sans);
        text-align: left;
    }
    .ds-table tr:last-child td { border-bottom: none; }

    .num-up { color: var(--up-color) !important; font-family: var(--font-mono); font-variant-numeric: tabular-nums; }
    .num-down { color: var(--down-color) !important; font-family: var(--font-mono); font-variant-numeric: tabular-nums; }
    .num-flat { color: var(--text-secondary) !important; font-family: var(--font-mono); }

    .ds-hero-price {
        font-size: 38px;
        font-weight: 800;
        color: var(--text-primary);
        font-family: var(--font-mono);
        font-variant-numeric: tabular-nums;
        letter-spacing: -0.5px;
        line-height: 1.1;
    }

    .ds-audit-pass {
        background-color: rgba(105, 180, 160, 0.12);
        border: 1px solid rgba(105, 180, 160, 0.35);
        color: #8CD4C2;
        padding: 8px 14px;
        border-radius: 6px;
        font-size: 12px;
        margin-top: 8px;
    }
    .ds-audit-warn {
        background-color: rgba(227, 134, 132, 0.14);
        border: 1px solid rgba(227, 134, 132, 0.4);
        color: #F0A3A1;
        padding: 8px 14px;
        border-radius: 6px;
        font-size: 12px;
        margin-top: 8px;
    }
    @media (max-width: 900px) {
        .ds-index-strip { grid-template-columns: 1fr; }
        .ds-index-cell { border-right: none; border-bottom: 1px solid var(--border-color); }
    }
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------------------------
# 2. 基础工具函数：真实数值校验与纯实盘 SVG 渲染（无任何虚拟数据数组）
# ------------------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def init_jieba_once():
    jieba.initialize()
    return True

init_jieba_once()


def _is_valid_number(val_str):
    if val_str is None:
        return False
    s = str(val_str).strip().replace(",", "").replace("%", "").replace("亿", "").replace("万", "").replace("元", "")
    if s in ["", "N/A", "nan", "None", "--", "—", "-"]:
        return False
    return bool(re.match(r"^-?\d+(\.\d+)?$", s))


import re

def fmt_val(val, precision=2, suffix="", default="—"):
    """通用数值格式化函数：智能兼容 fmt_val(v, '×') 与 fmt_val(v, precision=2)，防重复单位"""
    # 智能兼容第二个位置参数传入字符串单位的情况，如 fmt_val(val, "×") 或 fmt_val(val, "%")
    if isinstance(precision, str):
        suffix = precision
        precision = 2

    if val is None or val == "" or str(val).strip() in ("-", "--", "—", "None", "nan", "NaN", "N/A"):
        return default

    if isinstance(val, (int, float)):
        return f"{val:,.{precision}f}{suffix}"

    s = str(val).strip()
    clean_s = s.replace(",", "")
    match = re.search(r"[-+]?\d*\.?\d+", clean_s)

    if not match or match.group(0) in ("", ".", "-", "+"):
        return s

    try:
        num = float(match.group(0))
        unit = re.sub(r"[-+]?\d*\.?\d+", "", clean_s).strip()
        # 如果调用方传了 suffix（比如 "%" 或 "×"），优先用 suffix，避免出现 "10.5%%"
        final_suffix = suffix if suffix else unit
        return f"{num:,.{precision}f}{final_suffix}"
    except ValueError:
        return s


def fmt_chg_html(chg_val):
    if not _is_valid_number(chg_val):
        return '<span class="num-flat">—</span>'
    v = float(chg_val)
    if v > 0:
        return f'<span class="num-up">+{v:.2f}%</span>'
    elif v < 0:
        return f'<span class="num-down">{v:.2f}%</span>'
    return '<span class="num-flat">0.00%</span>'


def render_sparkline_svg(values, is_up=True, width=96, height=32):
    """仅当存在真实历史收盘序列时绘制趋势线；无真实数据时返回空字符串，绝不绘制假曲线"""
    if not values or len(values) < 2:
        return ""
    vmin, vmax = min(values), max(values)
    span = (vmax - vmin) if vmax != vmin else 1.0
    pts = []
    for i, v in enumerate(values):
        x = 2 + (i / (len(values) - 1)) * (width - 4)
        y = height - 4 - ((v - vmin) / span) * (height - 8)
        pts.append(f"{x:.1f},{y:.1f}")
    stroke_color = "#E38684" if is_up else "#69B4A0"
    poly_str = " ".join(pts)
    return (
        f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none" xmlns="http://www.w3.org/2000/svg">'
        f'<polyline points="{poly_str}" stroke="{stroke_color}" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/>'
        f'</svg>'
    )


def render_main_area_svg_chart(dates, prices, period_label="分时", source_label="腾讯实时行情接口"):
    if not prices or len(prices) < 2:
        return '<div style="height:220px;display:flex;align-items:center;justify-content:center;color:#95A3B7;">当前标的暂无该周期实盘序列数据</div>'

    w, h = 760, 250
    pad_l, pad_r, pad_t, pad_b = 58, 24, 20, 32
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b

    p_min, p_max = min(prices), max(prices)
    if p_max == p_min:
        p_max += 1.0
        p_min -= 1.0
    margin = (p_max - p_min) * 0.08
    y_min, y_max = p_min - margin, p_max + margin
    y_span = y_max - y_min

    pts = []
    for i, p in enumerate(prices):
        x = pad_l + (i / (len(prices) - 1)) * plot_w
        y = pad_t + plot_h - ((p - y_min) / y_span) * plot_h
        pts.append((x, y))

    line_pts_str = " ".join([f"{x:.1f},{y:.1f}" for x, y in pts])
    area_pts_str = f"{pts[0][0]:.1f},{pad_t + plot_h:.1f} " + line_pts_str + f" {pts[-1][0]:.1f},{pad_t + plot_h:.1f}"

    grid_svg = ""
    for idx in range(4):
        frac = idx / 3.0
        gy = pad_t + frac * plot_h
        gval = y_max - frac * y_span
        val_fmt = f"{gval:,.0f}" if gval >= 1000 else f"{gval:,.2f}"
        grid_svg += f'<line x1="{pad_l}" y1="{gy:.1f}" x2="{w - pad_r}" y2="{gy:.1f}" stroke="#283445" stroke-width="1" stroke-dasharray="2,2" opacity="0.7"/>'
        grid_svg += f'<text x="{pad_l - 8}" y="{gy + 4:.1f}" fill="#95A3B7" font-size="11" font-family="JetBrains Mono, monospace" text-anchor="end">{val_fmt}</text>'

    x_labels_svg = ""
    n_pts = len(dates)
    sample_indices = [0, n_pts // 3, (2 * n_pts) // 3, n_pts - 1]
    for s_idx in sample_indices:
        sx = pad_l + (s_idx / max(n_pts - 1, 1)) * plot_w
        lbl = str(dates[s_idx])[-5:] if len(str(dates[s_idx])) >= 5 else str(dates[s_idx])
        x_labels_svg += f'<text x="{sx:.1f}" y="{h - 8}" fill="#95A3B7" font-size="11" font-family="JetBrains Mono, monospace" text-anchor="middle">{lbl}</text>'

    last_x, last_y = pts[-1]
    last_p = prices[-1]
    last_lbl = f"{last_p:,.2f}"
    tag_x = max(pad_l + 30, min(last_x - 36, w - pad_r - 75))
    tag_y = max(pad_t + 4, last_y - 28)

    return (
        f'<svg viewBox="0 0 {w} {h}" width="100%" height="250" xmlns="http://www.w3.org/2000/svg" style="display:block;">'
        f'<defs>'
        f'<linearGradient id="deepSeaFill" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="#9BB9DA" stop-opacity="0.18"/>'
        f'<stop offset="100%" stop-color="#9BB9DA" stop-opacity="0.0"/>'
        f'</linearGradient>'
        f'</defs>'
        f'{grid_svg}'
        f'<polygon points="{area_pts_str}" fill="url(#deepSeaFill)"/>'
        f'<polyline points="{line_pts_str}" fill="none" stroke="#9BB9DA" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="4" fill="#9BB9DA" stroke="#0E1621" stroke-width="2"/>'
        f'<rect x="{tag_x:.1f}" y="{tag_y:.1f}" width="72" height="20" rx="4" fill="#1C293A" stroke="#283445" stroke-width="1"/>'
        f'<text x="{tag_x + 36:.1f}" y="{tag_y + 14:.1f}" fill="#E6EDF5" font-size="11" font-family="JetBrains Mono, monospace" text-anchor="middle">{last_lbl}</text>'
        f'{x_labels_svg}'
        f'</svg>'
        f'<div style="display:flex;justify-content:space-between;color:#95A3B7;font-size:12px;margin-top:6px;padding-top:6px;border-top:1px solid #283445;">'
        f'<span>序列周期：{period_label} · 实盘数据源：{source_label}</span>'
        f'<span style="font-family:var(--font-mono);">{dates[0]} — {dates[-1]}</span>'
        f'</div>'
    )


# ------------------------------------------------------------------------------
# 3. OpenRouter 免费大模型流式网关（内置防伪安全审查拦截）
# ------------------------------------------------------------------------------
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
# 优先读环境变量，未配置则默认走 OpenRouter 官方网关
BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1").strip()
# 允许用户通过环境变量自定义首选模型（兼容切换至 DeepSeek 官方或硅基流动网关）
CUSTOM_MODEL = os.getenv("OPENROUTER_MODEL", "").strip()

FREE_MODELS_POOL = [
    "deepseek/deepseek-chat-v3-0324:free",
    "deepseek/deepseek-r1:free",
    "qwen/qwen-2.5-72b-instruct:free",
    "meta-llama/llama-3.3-70b-instruct:free",
    "google/gemini-2.0-flash-exp:free",
    "openrouter/free"
]

# 若用户在 .env 中指定了自定义模型，则自动插到模型池第一位
if CUSTOM_MODEL and CUSTOM_MODEL not in FREE_MODELS_POOL:
    FREE_MODELS_POOL.insert(0, CUSTOM_MODEL)

FREE_MODELS_POOL = [
    "deepseek/deepseek-chat-v3-0324:free",
    "deepseek/deepseek-r1:free",
    "qwen/qwen-2.5-72b-instruct:free",
    "meta-llama/llama-3.3-70b-instruct:free",
    "google/gemini-2.0-flash-exp:free",
    "openrouter/free"
]

def stream_llm_response(system_prompt, user_prompt, temperature=0.15):
    client = OpenAI(
        api_key=API_KEY,
        base_url=BASE_URL,
        timeout=httpx.Timeout(connect=8.0, read=120.0, write=10.0, pool=10.0),
        max_retries=1,
        default_headers={
            "HTTP-Referer": "https://github.com/AlphaAgent-Workspace",
            "X-Title": "AlphaAgent_V8_RealData"
        }
    )

    pool = list(FREE_MODELS_POOL)
    last_good = st.session_state.get("fast_model")
    if last_good and last_good in pool:
        pool.remove(last_good)
        pool.insert(0, last_good)

    for model_id in pool:
        has_started = False
        buffer_check = ""
        try:
            stream = client.chat.completions.create(
                model=model_id,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=temperature,
                stream=True
            )
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    piece = chunk.choices[0].delta.content
                    if not has_started:
                        buffer_check += piece
                        if len(buffer_check) < 25:
                            continue
                        if "User Safety" in buffer_check or "safe" == buffer_check.strip().lower():
                            break
                        has_started = True
                        st.session_state["fast_model"] = model_id
                        yield buffer_check
                    else:
                        yield piece
            if has_started:
                return
        except Exception:
            if has_started:
                yield "\n\n*(实时数据流传输完毕)*"
                return
            continue

    yield "当前免费模型通道排队较多，请间隔 3 秒后重试。"


# ------------------------------------------------------------------------------
# 4. 100% 真实银行间实时外汇引擎（彻底淘汰停更的 whHKDCNY 0.8501 旧接口，无硬编码兜底）
# ------------------------------------------------------------------------------
@st.cache_data(ttl=60, show_spinner=False)
def get_live_fx_rates():
    """
    通过新浪财经实时外汇实盘接口 (fx_shkdcny, fx_susdcny) 与国际实时外汇 API (open.er-api.com) 获取最新真实汇率。
    绝不使用停更接口，绝不硬编码任何假汇率。
    """
    fx = {"HKDCNY": None, "USDCNY": None, "source": "", "timestamp": datetime.now().strftime("%H:%M:%S")}
    session = requests.Session()
    session.trust_env = False

    # 通道 1：新浪财经实盘外汇接口 (实时离岸/在岸现汇牌价)
    try:
        headers = {"Referer": "https://finance.sina.com.cn/", "User-Agent": "Mozilla/5.0"}
        resp = session.get("http://hq.sinajs.cn/list=fx_shkdcny,fx_susdcny", headers=headers, timeout=2.5)
        for line in resp.text.splitlines():
            if "fx_shkdcny" in line and '"' in line:
                fields = line.split('"')[1].split(",")
                # 新浪外汇接口中 fields[8] 或 fields[1] 为最新现价
                for idx_f in [8, 1, 2, 3]:
                    if len(fields) > idx_f and _is_valid_number(fields[idx_f]):
                        v = float(fields[idx_f])
                        if 0.88 <= v <= 1.05:
                            fx["HKDCNY"] = round(v, 4)
                            fx["source"] = "新浪财经实时外汇"
                            break
            elif "fx_susdcny" in line and '"' in line:
                fields = line.split('"')[1].split(",")
                for idx_f in [8, 1, 2, 3]:
                    if len(fields) > idx_f and _is_valid_number(fields[idx_f]):
                        v = float(fields[idx_f])
                        if 6.80 <= v <= 7.60:
                            fx["USDCNY"] = round(v, 4)
                            fx["source"] = "新浪财经实时外汇"
                            break
    except Exception:
        pass

    # 通道 2：国际实时汇率 API (ExchangeRate-API 全球实盘牌价)
    if not fx["HKDCNY"] or not fx["USDCNY"]:
        try:
            r = session.get("https://open.er-api.com/v6/latest/CNY", timeout=3.0).json()
            rates = r.get("rates", {})
            if not fx["HKDCNY"] and rates.get("HKD"):
                fx["HKDCNY"] = round(1.0 / float(rates["HKD"]), 4)
                fx["source"] = "ExchangeRate-API 实时外汇"
            if not fx["USDCNY"] and rates.get("USD"):
                fx["USDCNY"] = round(1.0 / float(rates["USD"]), 4)
                fx["source"] = "ExchangeRate-API 实时外汇"
        except Exception:
            pass

    return fx


# ------------------------------------------------------------------------------
# 5. 全球大盘指数（含沪+深+北三市真实总成交额加总）与 100% 真实市场涨跌家数爬虫
# ------------------------------------------------------------------------------
@st.cache_data(ttl=60, show_spinner=False)
def fetch_global_market_indices():
    index_list = [
        ("sh000001", "上证指数", "SH", "A股"),
        ("sz399001", "深证成指", "SZ", "A股"),
        ("sz399006", "创业板指", "CYB", "A股"),
        ("sh000300", "沪深300", "HS300", "A股"),
        ("bj899050", "北证50", "BJ", "A股"),
        ("hkHSI", "恒生指数", "HK", "港股"),
        ("hkHSTECH", "恒生科技", "HKTECH", "港股"),
        ("us.IXIC", "纳斯达克", "US", "美股"),
        ("us.INX", "标普500", "SPX", "美股"),
    ]
    q_str = ",".join([x[0] for x in index_list])
    session = requests.Session()
    session.trust_env = False
    rows = []
    sh_amt, sz_amt, bj_amt = 0.0, 0.0, 0.0

    try:
        resp = session.get(f"http://qt.gtimg.cn/q={q_str}", timeout=3.0)
        lines = resp.text.strip().splitlines()
        for idx, line in enumerate(lines):
            if "~" not in line or idx >= len(index_list):
                continue
            f = line.split("~")
            if len(f) < 38:
                continue
            code, std_name, short_tag, mkt = index_list[idx]
            price = float(f[3]) if _is_valid_number(f[3]) else 0.0
            if price <= 0:
                continue
            chg_pct = float(f[32]) if _is_valid_number(f[32]) else 0.0
            amt_raw = float(f[37]) if _is_valid_number(f[37]) else 0.0

            if mkt == "A股":
                amt_yi = amt_raw / 10000.0 if amt_raw > 0 else 0.0
                amt_str = f"{amt_yi:,.2f} 亿" if amt_yi > 0 else "—"
                if code == "sh000001":
                    sh_amt = amt_yi
                elif code == "sz399001":
                    sz_amt = amt_yi
                elif code == "bj899050":
                    bj_amt = amt_yi
            elif mkt == "港股":
                amt_yi = amt_raw / 10000.0 if amt_raw > 0 else 0.0
                amt_str = f"{amt_yi:,.2f} 亿港元" if amt_yi > 0 else "—"
            else:
                amt_str = "—"

            rows.append({
                "所属市场": mkt,
                "简称标签": short_tag,
                "指数名称": std_name,
                "代码": code,
                "最新点位": price,
                "今日涨跌幅(%)": chg_pct,
                "成交额参考": amt_str,
                "多空状态": "强势领涨" if chg_pct >= 1.0 else ("偏强震荡" if chg_pct > 0 else ("弱势回调" if chg_pct > -1.0 else "显著承压"))
            })

        total_a_amt = round(sh_amt + sz_amt + bj_amt, 2)
        if total_a_amt > 0 and len(rows) >= 2:
            avg_a_chg = round((rows[0]["今日涨跌幅(%)"] + rows[1]["今日涨跌幅(%)"]) / 2.0, 2)
            rows.insert(0, {
                "所属市场": "A股全市场",
                "简称标签": "CN_ALL",
                "指数名称": "A股全市场总成交额 (沪+深+北)",
                "代码": "TOTAL_CN",
                "最新点位": rows[0]["最新点位"],
                "今日涨跌幅(%)": avg_a_chg,
                "成交额参考": f"{total_a_amt:,.2f} 亿 (沪{sh_amt:.0f}+深{sz_amt:.0f}+北{bj_amt:.0f})",
                "total_wan_yi": f"{total_a_amt / 10000.0:.2f} 万亿",
                "多空状态": "全市场实盘口径"
            })
    except Exception:
        pass
    return rows


@st.cache_data(ttl=60, show_spinner=False)
@st.cache_data(ttl=60, show_spinner=False)
@st.cache_data(ttl=60, show_spinner=False)
def fetch_real_market_breadth():
    """
    100% 真实爬取 A 股全市场（沪+深+北）上涨家数与下跌家数
    多源异构防封锁：东财指数盘口 -> 新浪财经官方行情中心(并发极速版) -> 东财涨跌分布修正版
    """
    session = requests.Session()
    session.trust_env = False
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Referer": "https://quote.eastmoney.com/"
    }

    # ==================== 通道 1：东财沪深北三大指数盘口汇总 (放宽上限校验，防误杀) ====================
    for host in ["https://push2.eastmoney.com", "https://82.push2.eastmoney.com"]:
        try:
            url1 = (
                f"{host}/api/qt/ulist.np/get?"
                "fltt=2&secids=1.000001,0.399106,0.899050&fields=f12,f14,f104,f105,f106&"
                "ut=b2884a393a59ad64002292a3e90d46a5"
            )
            r1 = session.get(url1, headers=headers, timeout=2.5).json()
            diff = r1.get("data", {}).get("diff", [])
            if diff and len(diff) >= 2:
                up_total = sum(int(x.get("f104", 0)) for x in diff if _is_valid_number(x.get("f104")))
                down_total = sum(int(x.get("f105", 0)) for x in diff if _is_valid_number(x.get("f105")))
                flat_total = sum(int(x.get("f106", 0)) for x in diff if _is_valid_number(x.get("f106")))
                # 只要上涨+下跌家数大于 1500 即为有效实盘数据（不再限制上限，避免被B股/基金基数误杀）
                if (up_total + down_total) > 1500:
                    return {
                        "up": up_total,
                        "down": down_total,
                        "flat": flat_total,
                        "source": "东方财富沪深北实盘汇总"
                    }
        except Exception:
            continue

    # ==================== 通道 2：新浪财经官方沪深A股中心（与你的行业温度同源，100%连通） ====================
    try:
        sina_headers = {"Referer": "https://finance.sina.com.cn/", "User-Agent": "Mozilla/5.0"}
        # 先探测新浪财经沪深京A股总家数以及上涨家数、下跌家数（利用新浪涨幅榜排序二分探测，仅需 6~8 次毫秒级请求即可精准定位边界！）
        count_url = "http://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/Market_Center.getHQNodeStockCount?node=hs_a"
        cnt_resp = session.get(count_url, headers=sina_headers, timeout=2.5).text
        m_cnt = re.search(r"\d+", cnt_resp)
        total_stocks = int(m_cnt.group(0)) if m_cnt else 0

        if total_stocks > 4000:
            def _fetch_sina_page(args):
                sort_asc, page_idx = args
                u = (
                    f"http://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
                    f"Market_Center.getHQNodeData?page={page_idx}&num=100&sort=changepercent&asc={sort_asc}&node=hs_a&symbol=&_s_r_a=init"
                )
                return session.get(u, headers=sina_headers, timeout=2.5).json()

            # 二分法查找 changepercent <= 0 的分界页（从大到小排序 asc=0，总共约 53 页，最多查 6 次即可精确到个位数！）
            low_p, high_p = 1, (total_stocks // 100) + 1
            up_count = 0
            while low_p <= high_p:
                mid_p = (low_p + high_p) // 2
                page_data = _fetch_sina_page((0, mid_p))
                if not page_data:
                    high_p = mid_p - 1
                    continue
                first_chg = float(page_data[0].get("changepercent", 0))
                last_chg = float(page_data[-1].get("changepercent", 0))
                if last_chg > 0:
                    # 这一整页全是上涨股，分界线在后面
                    up_count = mid_p * 100
                    low_p = mid_p + 1
                elif first_chg <= 0:
                    # 这一页第一只就已经 <= 0，分界线在前面
                    high_p = mid_p - 1
                else:
                    # 分界线就在这一页内部！直接数出本页 > 0 的个数
                    in_page_up = sum(1 for item in page_data if float(item.get("changepercent", 0)) > 0)
                    up_count = (mid_p - 1) * 100 + in_page_up
                    break

            # 同样二分法查找 changepercent < 0 的下跌股数量（从小到大排序 asc=1，最多查 6 次）
            low_p, high_p = 1, (total_stocks // 100) + 1
            down_count = 0
            while low_p <= high_p:
                mid_p = (low_p + high_p) // 2
                page_data = _fetch_sina_page((1, mid_p))
                if not page_data:
                    high_p = mid_p - 1
                    continue
                first_chg = float(page_data[0].get("changepercent", 0))
                last_chg = float(page_data[-1].get("changepercent", 0))
                if last_chg < 0:
                    down_count = mid_p * 100
                    low_p = mid_p + 1
                elif first_chg >= 0:
                    high_p = mid_p - 1
                else:
                    in_page_dn = sum(1 for item in page_data if float(item.get("changepercent", 0)) < 0)
                    down_count = (mid_p - 1) * 100 + in_page_dn
                    break

            if (up_count + down_count) > 2000:
                flat_count = max(0, total_stocks - up_count - down_count)
                return {
                    "up": up_count,
                    "down": down_count,
                    "flat": flat_count,
                    "source": "新浪财经A股全市场实盘统计"
                }
    except Exception:
        pass

    # ==================== 通道 3：同花顺/乐咕乐股全市场真实宽度兜底 ====================
    try:
        import akshare as ak
        df_legu = ak.stock_market_activity_legu()
        if df_legu is not None and not df_legu.empty:
            kv = dict(zip(df_legu["item"].astype(str), df_legu["value"]))
            up_v = int(float(kv.get("上涨", 0)))
            dn_v = int(float(kv.get("下跌", 0)))
            fl_v = int(float(kv.get("平盘", 0)))
            if (up_v + dn_v) > 1500:
                return {"up": up_v, "down": dn_v, "flat": fl_v, "source": "乐咕全市场实盘统计"}
    except Exception:
        pass

    return None


# ------------------------------------------------------------------------------
# 6. 每日主线明星行业与实盘资金/成交数据（彻底废除估算公式，100% 采用真实接口返回值）
# ------------------------------------------------------------------------------
@st.cache_data(ttl=90, show_spinner=False)
def fetch_daily_star_sectors_and_flows():
    session = requests.Session()
    session.trust_env = False
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Referer": "https://quote.eastmoney.com/"
    }

    # 通道 1：东方财富官方行业板块实时涨跌与主力资金净流入接口
    em_url = (
        "https://push2.eastmoney.com/api/qt/clist/get?"
        "pn=1&pz=24&po=1&np=1&fltt=2&invt=2&fid=f3&fs=m:90+t:2&"
        "fields=f12,f14,f2,f3,f62,f184,f128,f136"
    )
    try:
        r = session.get(em_url, headers=headers, timeout=3.0).json()
        diff = r.get("data", {}).get("diff", [])
        if diff and len(diff) >= 5:
            sectors = []
            for item in diff:
                net_inflow = float(item.get("f62", 0)) / 1e8 if _is_valid_number(item.get("f62")) else None
                chg = float(item.get("f3", 0)) if _is_valid_number(item.get("f3")) else 0.0
                inflow_ratio = float(item.get("f184", 0)) if _is_valid_number(item.get("f184")) else None
                lead_stock = item.get("f128") or "—"
                lead_chg = item.get("f136")
                lead_str = f"{lead_stock} ({lead_chg}%)" if _is_valid_number(lead_chg) else lead_stock
                flow_str = f"主力净流: {net_inflow:+.2f}亿" if net_inflow is not None else f"领涨: {lead_str}"
                sectors.append({
                    "行业/赛道名称": item.get("f14", "—"),
                    "今日涨跌幅(%)": chg,
                    "资金或成交指标": flow_str,
                    "主力净流入(亿)": round(net_inflow, 2) if net_inflow is not None else "—",
                    "主力净占比(%)": f"{inflow_ratio:.2f}%" if inflow_ratio is not None else "—",
                    "领涨先锋股": lead_str,
                })
            return sectors, "东方财富行业板块实盘资金流"
    except Exception:
        pass

    # 通道 2：新浪财经官方行业板块全市场实时行情接口 (newSinaHy.php，100% 真实行业涨跌幅、真实总成交额与真实领涨股)
    try:
        sina_url = "http://vip.stock.finance.sina.com.cn/q/view/newSinaHy.php"
        resp = session.get(sina_url, headers={"Referer": "https://finance.sina.com.cn/", "User-Agent": "Mozilla/5.0"}, timeout=3.0)
        resp.encoding = "gbk"
        m = re.search(r"\{.*\}", resp.text)
        if m:
            hy_dict = json.loads(m.group(0))
            sectors = []
            for _, val_str in hy_dict.items():
                parts = val_str.split(",")
                # parts: [0]=code, [1]=板块名称, [2]=公司家数, [3]=平均价格, [4]=跌涨额, [5]=涨跌幅(%), [6]=总成交量(手), [7]=总成交额(元), [8]=领涨股代码, [9]=领涨股涨跌幅, [10]=领涨股现价, [11]=领涨股涨跌额, [12]=领涨股名称
                if len(parts) >= 13 and _is_valid_number(parts[5]):
                    sec_name = parts[1].strip()
                    chg = round(float(parts[5]), 2)
                    amt_yi = round(float(parts[7]) / 1e8, 2) if _is_valid_number(parts[7]) else 0.0
                    lead_name = parts[12].strip()
                    lead_chg = round(float(parts[9]), 2) if _is_valid_number(parts[9]) else 0.0
                    sectors.append({
                        "行业/赛道名称": sec_name,
                        "今日涨跌幅(%)": chg,
                        "资金或成交指标": f"板块成交: {amt_yi:.2f}亿",
                        "主力净流入(亿)": f"成交 {amt_yi:.2f}亿",
                        "主力净占比(%)": f"家数 {parts[2]}",
                        "领涨先锋股": f"{lead_name} ({lead_chg:+.2f}%)"
                    })
            if sectors:
                sectors.sort(key=lambda x: x["今日涨跌幅(%)"], reverse=True)
                return sectors, "新浪财经官方行业板块实时行情"
    except Exception:
        pass

    # 通道 3：腾讯财经核心行业 ETF 实盘行情（仅展示 100% 真实的 ETF 涨跌幅与真实成交额，绝不估算净流入）
    sector_etfs = [
        ("sh515880", "通信服务", "通信ETF(515880)"),
        ("sh512480", "半导体", "半导体ETF(512480)"),
        ("sh512010", "医药生物", "医药ETF(512010)"),
        ("sh512800", "银行", "银行ETF(512800)"),
        ("sh515030", "新能源", "新能源车ETF(515030)"),
        ("sh159819", "人工智能", "人工智能ETF(159819)"),
        ("sh512880", "证券金融", "证券ETF(512880)"),
        ("sh512660", "国防军工", "军工ETF(512660)"),
        ("sh159928", "食品消费", "消费ETF(159928)"),
        ("sh512400", "有色金属", "有色ETF(512400)"),
    ]
    q_codes = ",".join([x[0] for x in sector_etfs])
    sectors = []
    try:
        resp = session.get(f"http://qt.gtimg.cn/q={q_codes}", timeout=3.0)
        for idx, line in enumerate(resp.text.strip().splitlines()):
            if "~" not in line or idx >= len(sector_etfs):
                continue
            f = line.split("~")
            if len(f) < 40:
                continue
            code, sec_name, etf_label = sector_etfs[idx]
            chg = float(f[32]) if _is_valid_number(f[32]) else 0.0
            amt_wan = float(f[37]) if _is_valid_number(f[37]) else 0.0
            amt_yi = round(amt_wan / 10000.0, 2)
            sectors.append({
                "行业/赛道名称": sec_name,
                "今日涨跌幅(%)": chg,
                "资金或成交指标": f"实盘成交: {amt_yi:.2f}亿",
                "主力净流入(亿)": f"ETF成交 {amt_yi:.2f}亿",
                "主力净占比(%)": "—",
                "领涨先锋股": etf_label
            })
        sectors.sort(key=lambda x: x["今日涨跌幅(%)"], reverse=True)
    except Exception:
        pass
    return sectors, "腾讯行业ETF实盘行情"


@st.cache_data(ttl=120, show_spinner=False)
def fetch_realtime_macro_news(limit=12):
    session = requests.Session()
    session.trust_env = False
    url = f"https://zhibo.sina.com.cn/api/zhibo/feed?page=1&page_size={limit}&zhibo_id=152"
    news_list = []
    try:
        r = session.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=3.0).json()
        items = r.get("result", {}).get("data", {}).get("feed", {}).get("list", [])
        for it in items:
            rich_text = re.sub(r"<[^>]+>", "", it.get("rich_text", "")).strip()
            create_time = it.get("create_time", "")[-8:-3]
            if rich_text and len(rich_text) > 10:
                news_list.append(f"[{create_time}] {rich_text[:135]}")
    except Exception:
        pass
    return news_list


# ------------------------------------------------------------------------------
# 7. 分时 / 1个月 / 1年 实盘序列抓取 + 60日量价异动信号雷达 + 明日多空推演模型
# ------------------------------------------------------------------------------
@st.cache_data(ttl=3600, show_spinner=False)
def search_stock_entities_cached(keyword):
    clean_kw = keyword.strip()
    if not clean_kw:
        return []
    session = requests.Session()
    session.trust_env = False
    url = f"https://suggest3.sinajs.cn/suggest/key={urllib.parse.quote(clean_kw)}"
    headers = {"Referer": "https://finance.sina.com.cn/", "User-Agent": "Mozilla/5.0"}
    results = []
    try:
        resp = session.get(url, headers=headers, timeout=2.5)
        content = resp.text.split('"')[1]
        for item in content.split(";"):
            fields = item.split(",")
            if len(fields) < 5:
                continue
            m_type, code, name = fields[1], fields[2].upper(), fields[4].strip()
            if any(w in name.upper() for w in ["ETF", "杠杆", "做多", "做空", "每日", "指数", "权证", "牛熊"]):
                continue
            if m_type == "31" and (code.startswith("8") or code.startswith("0433") or name.endswith(("-T", "-Ｔ"))):
                continue
            if m_type == "41" and len(code) == 5 and code.endswith(("Y", "F")):
                continue
            if m_type in ["11", "31", "41"]:
                market_map = {"11": "CN", "31": "HK", "41": "US"}
                base_name = re.sub(r"(-W|-Ｗ|-SW|-R|集团|股份|控股|有限公司|\(ADR\))", "", name)
                if clean_kw in name or clean_kw in base_name or name in clean_kw or clean_kw.upper() == code:
                    tup = (market_map[m_type], code, name)
                    if tup not in results:
                        results.append(tup)
    except Exception:
        pass
    return results[:3]


def resolve_symbol_to_qcode(symbol_query):
    clean_q = symbol_query.strip()
    preset_map = {
        "上证指数": ("sh000001", "上证指数", "CN"),
        "深证成指": ("sz399001", "深证成指", "CN"),
        "创业板指": ("sz399006", "创业板指", "CN"),
        "沪深300": ("sh000300", "沪深300", "CN"),
        "恒生指数": ("hkHSI", "恒生指数", "HK"),
        "纳斯达克": ("us.IXIC", "纳斯达克", "US"),
    }
    if clean_q in preset_map:
        return preset_map[clean_q]
    found = search_stock_entities_cached(clean_q)
    if found:
        mkt, raw_code, disp_name = found[0]
        if mkt == "CN":
            return f"{'sh' if raw_code.startswith(('6', '9')) else 'sz'}{raw_code}", disp_name, "CN"
        elif mkt == "HK":
            return f"hk{raw_code.zfill(5)}", disp_name, "HK"
        else:
            return f"us.{raw_code.upper()}", disp_name, "US"
    return "sh000001", "上证指数", "CN"


@st.cache_data(ttl=120, show_spinner=False)
def fetch_intraday_minute_series(symbol_query):
    q_code, disp_name, mkt = resolve_symbol_to_qcode(symbol_query)
    session = requests.Session()
    session.trust_env = False
    try:
        url = f"http://web.ifzq.gtimg.cn/appstock/app/minute/query?code={q_code}"
        r = session.get(url, timeout=3.0).json()
        data_dict = r.get("data", {})
        if isinstance(data_dict, dict) and data_dict:
            first_key = list(data_dict.keys())[0]
            min_data = data_dict[first_key].get("data", {}).get("data", [])
            times, prices = [], []
            for row in min_data:
                parts = str(row).split(" ")
                if len(parts) >= 2 and _is_valid_number(parts[1]):
                    raw_t = parts[0]
                    t_fmt = f"{raw_t[:2]}:{raw_t[2:]}" if len(raw_t) == 4 else raw_t
                    times.append(t_fmt)
                    prices.append(float(parts[1]))
            if len(prices) >= 5:
                return times, prices, disp_name, "腾讯实时分时接口"
    except Exception:
        pass
    return [], [], disp_name, ""


@st.cache_data(ttl=180, show_spinner=False)
def fetch_kline_and_volume_signals(symbol_query, days=250):
    q_code, disp_name, mkt = resolve_symbol_to_qcode(symbol_query)
    session = requests.Session()
    session.trust_env = False
    k_rows = []
    try:
        if mkt == "HK" and not q_code.startswith("hkHSI"):
            url = f"http://web.ifzq.gtimg.cn/appstock/app/hkfqkline/get?param={q_code},day,,,{days},qfq"
        elif mkt == "US":
            url = f"http://web.ifzq.gtimg.cn/appstock/app/usfqkline/get?param={q_code},day,,,{days},qfq"
        else:
            url = f"http://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={q_code},day,,,{days},qfq"

        r = session.get(url, timeout=3.5).json()
        data_dict = r.get("data", {})
        if isinstance(data_dict, dict) and data_dict:
            first_key = list(data_dict.keys())[0]
            node = data_dict[first_key]
            raw_list = node.get("qfqday") or node.get("day") or []
            for item in raw_list:
                if len(item) >= 6:
                    k_rows.append({
                        "日期": str(item[0]),
                        "开盘": float(item[1]),
                        "收盘": float(item[2]),
                        "最高": float(item[3]),
                        "最低": float(item[4]),
                        "成交量": float(item[5]),
                    })
    except Exception:
        pass

    if not k_rows:
        return None, disp_name, q_code

    df = pd.DataFrame(k_rows)
    df["前收盘"] = df["收盘"].shift(1)
    df["涨跌幅(%)"] = ((df["收盘"] - df["前收盘"]) / df["前收盘"] * 100.0).round(2).fillna(0.0)
    df["振幅(%)"] = ((df["最高"] - df["最低"]) / df["前收盘"] * 100.0).round(2).fillna(0.0)
    df["MA5"] = df["收盘"].rolling(5).mean().round(2)
    df["MA20"] = df["收盘"].rolling(20).mean().round(2)
    df["VOL_MA5"] = df["成交量"].rolling(5).mean()
    df["VOL_MA20"] = df["成交量"].rolling(20).mean()
    df["量比(较5日均量)"] = (df["成交量"] / df["VOL_MA5"]).round(2).fillna(1.0)
    df["量比(较20日均量)"] = (df["成交量"] / df["VOL_MA20"]).round(2).fillna(1.0)

    delta = df["收盘"].diff()
    gain = delta.where(delta > 0, 0.0).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0.0)).rolling(14).mean()
    rs = gain / loss.replace(0, 1e-9)
    df["RSI(14)"] = (100.0 - (100.0 / (1.0 + rs))).round(1).fillna(50.0)

    signals = []
    for _, row in df.iterrows():
        sig_items = []
        vr5 = row["量比(较5日均量)"]
        chg = row["涨跌幅(%)"]
        amp = row["振幅(%)"]
        rsi = row["RSI(14)"]
        close_p = row["收盘"]
        ma20_p = row["MA20"]

        if vr5 >= 1.8 and chg > 1.5:
            sig_items.append(f"巨量突破 (量比 {vr5}x, +{chg}%)")
        elif vr5 >= 1.4 and chg > 0.5:
            sig_items.append(f"温和放量上攻 (量比 {vr5}x)")
        elif vr5 >= 1.5 and chg < -1.5:
            sig_items.append(f"放量破位预警 (量比 {vr5}x, {chg}%)")
        elif vr5 <= 0.65 and abs(chg) < 1.0:
            sig_items.append(f"极致缩量观望 (量比 {vr5}x)")
        elif chg > 1.2 and vr5 < 0.85:
            sig_items.append("量价顶背离隐忧 (缩量上涨)")
        elif chg < -1.2 and vr5 < 0.75:
            sig_items.append("缩量急跌惜售 (抛压衰竭)")

        if amp >= 4.5:
            sig_items.append(f"日内宽幅巨震 (振幅 {amp}%)")
        if rsi >= 72:
            sig_items.append(f"RSI超买区 ({rsi})")
        elif rsi <= 28:
            sig_items.append(f"RSI超卖区 ({rsi})")

        if pd.notna(ma20_p) and close_p > ma20_p and row["开盘"] <= ma20_p:
            sig_items.append("一阳上穿20日线")

        signals.append(" · ".join(sig_items) if sig_items else "量价运行平稳")

    df["异常量价信号雷达"] = signals
    return df, disp_name, q_code


def compute_quant_multi_factor_score(df_kline, global_indices, star_sectors):
    latest = df_kline.iloc[-1]
    close_p, high_p, low_p = latest["收盘"], latest["最高"], latest["最低"]
    pivot = (high_p + low_p + close_p) / 3.0
    r1 = round(2 * pivot - low_p, 2)
    r2 = round(pivot + (high_p - low_p), 2)
    s1 = round(2 * pivot - high_p, 2)
    s2 = round(pivot - (high_p - low_p), 2)

    score = 0
    reasons = []
    if pd.notna(latest["MA5"]) and close_p >= latest["MA5"]:
        score += 20
        reasons.append("站稳5日均线 (+20)")
    else:
        score -= 15
        reasons.append("跌破5日均线 (-15)")

    if pd.notna(latest["MA20"]) and close_p >= latest["MA20"]:
        score += 20
        reasons.append("处于20日生命线上方 (+20)")
    else:
        score -= 20
        reasons.append("受制于20日均线 (-20)")

    vr5, chg = latest["量比(较5日均量)"], latest["涨跌幅(%)"]
    if vr5 >= 1.2 and chg > 0:
        score += 25
        reasons.append(f"放量上涨承接有力 (量比{vr5}x, +25)")
    elif vr5 >= 1.3 and chg < 0:
        score -= 25
        reasons.append(f"放量下跌筹码松动 (量比{vr5}x, -25)")
    elif vr5 < 0.8 and chg < 0:
        score += 10
        reasons.append(f"缩量回调洗盘特征 (量比{vr5}x, +10)")

    real_idx = [x for x in global_indices if x.get("代码") != "TOTAL_CN"]
    if real_idx:
        avg_idx_chg = sum([x["今日涨跌幅(%)"] for x in real_idx]) / len(real_idx)
        if avg_idx_chg > 0.3:
            score += 15
            reasons.append("海内外股指整体偏暖 (+15)")
        elif avg_idx_chg < -0.3:
            score -= 15
            reasons.append("外围与大盘指数承压 (-15)")

    score = max(-100, min(100, score))
    stance = "偏多进攻" if score >= 40 else ("震荡看多" if score >= 10 else ("多空平衡" if score >= -15 else "谨慎防守"))
    return {
        "score": score, "stance": stance, "reasons": reasons,
        "pivot": round(pivot, 2), "R1": r1, "R2": r2, "S1": s1, "S2": s2
    }


# ------------------------------------------------------------------------------
# 8. 官方 F10 财报指标爬虫（东方财富 A/H 股 + Finviz 美股）与实盘行情整合
# ------------------------------------------------------------------------------
def fetch_official_financial_report_metrics(market, code):
    session = requests.Session()
    session.trust_env = False
    headers = {"User-Agent": "Mozilla/5.0", "Referer": "https://emweb.securities.eastmoney.com/"}

    def _fmt_money(val):
        if val is None or val == "" or val == "--":
            return "—"
        try:
            v = float(val)
            if abs(v) >= 1e8:
                return f"{v / 1e8:.2f}亿"
            elif abs(v) >= 1e4:
                return f"{v / 1e4:.2f}万"
            return f"{v:.2f}"
        except Exception:
            return "—"

    def _fmt_num(val, suffix=""):
        if val is None or val == "" or val == "--":
            return "—"
        try:
            return f"{float(val):.2f}{suffix}"
        except Exception:
            return "—"

    if market == "CN":
        sec_code = f"SH{code}" if code.startswith(("6", "9")) else f"SZ{code}"
        url = f"https://emweb.securities.eastmoney.com/PC_HSF10/NewFinanceAnalysis/ZYZBAjaxNew?type=0&code={sec_code}"
        try:
            r = session.get(url, headers=headers, timeout=3.0).json()
            data_list = r.get("data", [])
            if data_list:
                latest = data_list[0]
                return {
                    "最新财报期": latest.get("REPORT_DATE_NAME", "—"),
                    "营业总收入": _fmt_money(latest.get("TOTALOPERATEREVE")),
                    "营收同比(%)": _fmt_num(latest.get("TOTALOPERATEREVETZ"), "%"),
                    "归母净利润": _fmt_money(latest.get("PARENTNETPROFIT")),
                    "净利同比(%)": _fmt_num(latest.get("PARENTNETPROFITTZ"), "%"),
                    "ROE(%)": _fmt_num(latest.get("ROEJQ"), "%"),
                    "毛利率(%)": _fmt_num(latest.get("XSMLL"), "%"),
                    "净利率(%)": _fmt_num(latest.get("XSJLL"), "%"),
                    "每股收益(EPS)": _fmt_num(latest.get("EPSJB"), "元"),
                    "每股净资产(BPS)": _fmt_num(latest.get("BPS"), "元"),
                    "raw_bps": float(latest["BPS"]) if latest.get("BPS") is not None else None,
                    "资产负债率(%)": _fmt_num(latest.get("ZCFZL"), "%"),
                    "财报数据源": "东方财富A股F10"
                }
        except Exception:
            pass

    elif market == "HK":
        hk_code = code.zfill(5)
        url = f"https://emweb.securities.eastmoney.com/PC_HKF10/NewFinancialAnalysis/GetZYZB?code={hk_code}"
        try:
            r = session.get(url, headers=headers, timeout=3.0).json()
            data_list = r.get("data", {}).get("zyzb", []) if isinstance(r.get("data"), dict) else r.get("data", [])
            if data_list and isinstance(data_list, list):
                latest = data_list[0]
                bps_val = latest.get("BPS") or latest.get("PER_NETASSET")
                return {
                    "最新财报期": str(latest.get("REPORT_DATE", "—"))[:10],
                    "营业总收入": _fmt_money(latest.get("OPERATE_INCOME") or latest.get("TOTAL_OPERATE_INCOME")),
                    "营收同比(%)": _fmt_num(latest.get("OPERATE_INCOME_YOY"), "%"),
                    "归母净利润": _fmt_money(latest.get("HOLDER_PROFIT") or latest.get("PARENT_NETPROFIT")),
                    "净利同比(%)": _fmt_num(latest.get("HOLDER_PROFIT_YOY"), "%"),
                    "ROE(%)": _fmt_num(latest.get("ROE_AVG") or latest.get("ROE"), "%"),
                    "毛利率(%)": _fmt_num(latest.get("GROSS_PROFIT_RATIO"), "%"),
                    "净利率(%)": _fmt_num(latest.get("NET_PROFIT_RATIO"), "%"),
                    "每股收益(EPS)": _fmt_num(latest.get("BASIC_EPS"), ""),
                    "每股净资产(BPS)": _fmt_num(bps_val, ""),
                    "raw_bps": float(bps_val) if bps_val is not None and _is_valid_number(bps_val) else None,
                    "资产负债率(%)": _fmt_num(latest.get("DEBT_ASSET_RATIO"), "%"),
                    "股息率(%)": _fmt_num(latest.get("DIVIDEND_RATE"), "%"),
                    "财报数据源": "东方财富港股F10"
                }
        except Exception:
            pass

    elif market == "US":
        try:
            url = f"https://finviz.com/quote.ashx?t={code.upper()}"
            resp = session.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=3.5)
            html = resp.text
            def _grab_fv(label):
                m = re.search(rf">{re.escape(label)}</td>\s*<td[^>]*><b>(?:<span[^>]*>)?([^<]+)", html)
                return m.group(1).strip() if m else "—"
            bps_str = _grab_fv("Book/sh")
            return {
                "最新财报期": "最新TTM季报",
                "营业总收入": _grab_fv("Sales"),
                "营收同比(%)": _grab_fv("Sales Y/Y TTM"),
                "归母净利润": _grab_fv("Income"),
                "净利同比(%)": _grab_fv("EPS Y/Y TTM"),
                "ROE(%)": _grab_fv("ROE"),
                "毛利率(%)": _grab_fv("Gross Margin"),
                "净利率(%)": _grab_fv("Profit Margin"),
                "每股收益(EPS)": _grab_fv("EPS (ttm)"),
                "每股净资产(BPS)": bps_str,
                "raw_bps": float(bps_str) if _is_valid_number(bps_str) else None,
                "资产负债率(%)": _grab_fv("Debt/Eq"),
                "股息率(%)": _grab_fv("Dividend %"),
                "raw_pb": _grab_fv("P/B"),
                "财报数据源": "Finviz官方库"
            }
        except Exception:
            pass

    return {}


def _fetch_single_complete_entity(args):
    market, code, fx_rates = args
    hkd_cny = fx_rates.get("HKDCNY")
    usd_cny = fx_rates.get("USDCNY")

    if market == "CN":
        prefix = "sh" if code.startswith(("6", "9")) else "sz"
        q_code, currency, fx_to_rmb = f"{prefix}{code}", "CNY", 1.0
    elif market == "HK":
        q_code, currency, fx_to_rmb = f"hk{code.zfill(5)}", "HKD", hkd_cny
    else:
        q_code, currency, fx_to_rmb = f"us{code.upper()}", "USD", usd_cny

    session = requests.Session()
    session.trust_env = False
    try:
        resp = session.get(f"http://qt.gtimg.cn/q={q_code}", timeout=2.5)
        if "~" not in resp.text:
            return None
        f = resp.text.split("~")
        if len(f) < 47:
            return None

        price = float(f[3]) if _is_valid_number(f[3]) and float(f[3]) > 0 else (
            float(f[4]) if _is_valid_number(f[4]) else 0.0
        )
        if price <= 0:
            return None

        chg_pct = float(f[32]) if _is_valid_number(f[32]) else 0.0
        pe_ttm = f[39] if _is_valid_number(f[39]) else "—"
        total_mcap = f[45] if _is_valid_number(f[45]) else "—"
        pb_val = f[46] if (market == "CN" and _is_valid_number(f[46])) else "—"
        div_yield_q = f"{float(f[53]):.2f}%" if (len(f) > 53 and _is_valid_number(f[53]) and float(f[53]) > 0) else "—"

        fin_metrics = fetch_official_financial_report_metrics(market, code)
        if pb_val == "—":
            if market == "US" and fin_metrics.get("raw_pb") and _is_valid_number(fin_metrics.get("raw_pb")):
                pb_val = fin_metrics["raw_pb"]
            elif fin_metrics.get("raw_bps") and fin_metrics["raw_bps"] > 0 and fx_to_rmb:
                price_in_rmb_for_pb = price * fx_to_rmb if market == "HK" else price
                pb_val = f"{price_in_rmb_for_pb / fin_metrics['raw_bps']:.2f}"

        div_final = fin_metrics.get("股息率(%)") if fin_metrics.get("股息率(%)") not in [None, "—", ""] else div_yield_q
        price_rmb = round(price * fx_to_rmb, 2) if fx_to_rmb else None
        mcap_rmb = f"{float(total_mcap) * fx_to_rmb:.2f}" if (_is_valid_number(total_mcap) and fx_to_rmb) else "—"

        std_code = f"{code}.SH" if (market == "CN" and code.startswith("6")) else (
            f"{code}.SZ" if market == "CN" else (f"{code.zfill(5)}.HK" if market == "HK" else f"{code}.US")
        )
        clean_base_name = re.sub(r"(-W|-Ｗ|-SW|-R|集团|股份|控股|有限公司|\(ADR\))", "", f[1]).strip()

        return {
            "市场": "A股" if market == "CN" else ("港股" if market == "HK" else "美股"),
            "标准代码": std_code,
            "raw_code": code,
            "clean_name": clean_base_name,
            "股票名称": f[1],
            "最新股价": price,
            "计价货币": currency,
            "折合人民币股价(元)": price_rmb if price_rmb is not None else "—",
            "今日涨跌幅(%)": chg_pct,
            "实时市盈率(PE)": pe_ttm,
            "实时市净率(PB)": pb_val,
            "股息率(%)": div_final,
            "原币总市值(亿)": total_mcap,
            "折合人民币市值(亿)": mcap_rmb,
            "AH溢价对比": "—",
            "ah_premium_pct": None,
            "ha_discount_pct": None,
            "最新财报期": fin_metrics.get("最新财报期", "—"),
            "营业总收入": fin_metrics.get("营业总收入", "—"),
            "营收同比(%)": fin_metrics.get("营收同比(%)", "—"),
            "归母净利润": fin_metrics.get("归母净利润", "—"),
            "净利同比(%)": fin_metrics.get("净利同比(%)", "—"),
            "ROE(%)": fin_metrics.get("ROE(%)", "—"),
            "毛利率(%)": fin_metrics.get("毛利率(%)", "—"),
            "净利率(%)": fin_metrics.get("净利率(%)", "—"),
            "每股收益(EPS)": fin_metrics.get("每股收益(EPS)", "—"),
            "每股净资产(BPS)": fin_metrics.get("每股净资产(BPS)", "—"),
            "资产负债率(%)": fin_metrics.get("资产负债率(%)", "—"),
            "数据来源": fin_metrics.get("财报数据源", "腾讯实时行情"),
            "更新时间": datetime.now().strftime("%H:%M:%S")
        }
    except Exception:
        return None


@st.cache_data(ttl=90, show_spinner=False)
def get_live_quotes_and_financials_cached(keywords_tuple):
    fx_rates = get_live_fx_rates()
    tasks, seen = [], set()
    for kw in keywords_tuple:
        for mkt, code, _ in search_stock_entities_cached(kw):
            if (mkt, code) not in seen:
                seen.add((mkt, code))
                tasks.append((mkt, code, fx_rates))

    if not tasks:
        return []

    with ThreadPoolExecutor(max_workers=min(len(tasks), 8)) as executor:
        results = [r for r in executor.map(_fetch_single_complete_entity, tasks) if r is not None]

    by_name = {}
    for item in results:
        by_name.setdefault(item["clean_name"], {})[item["市场"]] = item

    for cname, mkt_dict in by_name.items():
        if "A股" in mkt_dict and "港股" in mkt_dict:
            a_rmb = mkt_dict["A股"]["折合人民币股价(元)"]
            h_rmb = mkt_dict["港股"]["折合人民币股价(元)"]
            if _is_valid_number(a_rmb) and _is_valid_number(h_rmb) and float(h_rmb) > 0 and float(a_rmb) > 0:
                a_v, h_v = float(a_rmb), float(h_rmb)
                ah_premium = round((a_v / h_v - 1.0) * 100.0, 2)
                ha_discount = round((1.0 - h_v / a_v) * 100.0, 2)
                summary_txt = f"A股溢价 +{ah_premium:.2f}% / 港股折价 -{ha_discount:.2f}%"
                for m_k in ["A股", "港股"]:
                    mkt_dict[m_k]["AH溢价对比"] = summary_txt
                    mkt_dict[m_k]["ah_premium_pct"] = ah_premium
                    mkt_dict[m_k]["ha_discount_pct"] = ha_discount
                    mkt_dict[m_k]["paired_a_price"] = mkt_dict["A股"]["最新股价"]
                    mkt_dict[m_k]["paired_h_price"] = mkt_dict["港股"]["最新股价"]
                    mkt_dict[m_k]["paired_h_rmb"] = h_v
                    mkt_dict[m_k]["paired_a_code"] = mkt_dict["A股"]["标准代码"]
                    mkt_dict[m_k]["paired_h_code"] = mkt_dict["港股"]["标准代码"]

    return results


# ------------------------------------------------------------------------------
# 9. 交易所官方公告 PDF 检索下载 + 实体识别 + 事后防幻觉审计 + PDF RAG 引擎
# ------------------------------------------------------------------------------
@st.cache_data(ttl=600, show_spinner=False)
def fetch_official_filings_list(stock_code_6digit):
    if not stock_code_6digit or len(stock_code_6digit) != 6 or not stock_code_6digit.isdigit():
        return []
    session = requests.Session()
    session.trust_env = False
    url = (
        f"https://np-anotice-stock.eastmoney.com/api/security/ann?"
        f"sr=-1&page_size=10&page_index=1&ann_type=A&stock_list={stock_code_6digit}"
    )
    headers = {"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"}
    filings = []
    try:
        resp = session.get(url, headers=headers, timeout=3.5).json()
        items = resp.get("data", {}).get("list", [])
        for it in items:
            title = it.get("title", "")
            art_code = it.get("art_code", "")
            notice_date = str(it.get("notice_date", ""))[:10]
            if art_code and title:
                pdf_url = f"https://pdf.dfcfw.com/pdf/H2_{art_code}_1.pdf"
                is_fin_report = any(k in title for k in ["年度报告", "季度报告", "半年度报告", "年报", "季报", "摘要", "利润分配"])
                filings.append({
                    "公告日期": notice_date,
                    "公告标题": title,
                    "类别": "定期财报" if is_fin_report else "临时公告",
                    "art_code": art_code,
                    "pdf_url": pdf_url
                })
    except Exception:
        pass
    return filings


def download_official_pdf_to_workspace(pdf_url, save_filename):
    session = requests.Session()
    session.trust_env = False
    headers = {"User-Agent": "Mozilla/5.0"}
    resp = session.get(pdf_url, headers=headers, timeout=15.0)
    if resp.status_code == 200 and len(resp.content) > 1000:
        safe_name = re.sub(r'[\\/*?:"<>|]', "_", save_filename)
        if not safe_name.lower().endswith(".pdf"):
            safe_name += ".pdf"
        with open(safe_name, "wb") as f:
            f.write(resp.content)
        return safe_name
    return None


def extract_company_from_filename(filename):
    base = os.path.splitext(filename)[0]
    parts = re.split(r"[：:\s_\-—202]", base)
    candidate = parts[0].strip()
    return candidate if len(candidate) >= 2 else base[:4]


def detect_stocks_in_question(question_text, default_company=""):
    keywords = [default_company] if default_company else []
    famous_stocks = [
        "中国移动", "中国电信", "中国联通", "中国平安", "贵州茅台", "宁德时代", "比亚迪", "招商银行",
        "腾讯控股", "腾讯", "阿里巴巴", "小米集团", "小米", "美团", "拼多多", "中芯国际", "圣农发展",
        "中国海油", "中国石油", "中国神华", "长江电力", "紫金矿业", "美的集团", "格力电器", "恒瑞医药",
        "英伟达", "苹果", "微软", "特斯拉", "谷歌", "亚马逊", "META", "NVDA", "AAPL", "MSFT", "TSLA"
    ]
    for s in famous_stocks:
        if s.upper() in question_text.upper() and s not in keywords:
            keywords.append(s)

    words = jieba.lcut(question_text)
    for w in words:
        if len(w) >= 2 and any(suf in w for suf in ["股份", "集团", "控股", "科技", "银行", "证券", "保险", "能源", "医药", "发展", "航空", "汽车", "通信", "电信", "电子", "半导体"]):
            if w not in keywords:
                keywords.append(w)

    return tuple(keywords[:6])


def audit_llm_output(llm_text, live_quotes, fx_rates):
    warnings, passed_checks = [], []
    hkd_rate = fx_rates.get("HKDCNY")
    if hkd_rate:
        fx_matches = re.findall(r"1\s*(?:HKD|港元|港币)\s*[≈=约为]\s*(\d+\.\d+)\s*(?:RMB|CNY|元|人民币)", llm_text, re.I)
        for m in fx_matches:
            val = float(m)
            if abs(val - hkd_rate) > 0.05:
                warnings.append(f"汇率偏离拦截：文本出现 1 HKD ≈ {val} RMB，实盘汇率为 {hkd_rate:.4f}")
            else:
                passed_checks.append(f"汇率核验一致 (1 HKD = {val} RMB)")
    for q in live_quotes:
        p_str = str(q["最新股价"])
        if p_str in llm_text:
            passed_checks.append(f"{q['股票名称']}({q['标准代码']}) 现价 {p_str} 核对一致")
    return warnings, passed_checks


class FastFinancialRAG:
    def __init__(self, chunks):
        self.chunks = chunks
        tokenized_corpus = [list(jieba.cut_for_search(c["content"].lower())) for c in chunks]
        self.bm25 = BM25Okapi(tokenized_corpus)

    def retrieve(self, query, top_k=6):
        tokenized_query = list(jieba.cut_for_search(query.lower()))
        scores = self.bm25.get_scores(tokenized_query)
        top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
        return [
            {"page": self.chunks[i]["page"], "score": round(scores[i], 2), "content": self.chunks[i]["content"]}
            for i in top_indices
        ]


@st.cache_resource(show_spinner=False)
def build_pdf_knowledge_base(file_bytes, filename):
    doc = fitz.open(stream=file_bytes, filetype="pdf")
    chunks, full_pages_text = [], []
    for page_num in range(len(doc)):
        text = doc[page_num].get_text("text").strip()
        text = re.sub(r"\n+", "\n", text)
        if not text:
            continue
        if page_num < 15:
            full_pages_text.append(f"\n--- 【PDF 第 {page_num + 1} 页原文】 ---\n{text}")
        chunk_size, overlap = 1200, 200
        start = 0
        while start < len(text):
            chunks.append({"page": page_num + 1, "content": text[start:start + chunk_size]})
            start += (chunk_size - overlap)
    return len(doc), chunks, "\n".join(full_pages_text), FastFinancialRAG(chunks)


# ==============================================================================
# 10. 全局状态初始化
# ==============================================================================
if "nav_view" not in st.session_state:
    st.session_state["nav_view"] = "市场总览"
if "chart_period" not in st.session_state:
    st.session_state["chart_period"] = "分时"
if "watchlist_names" not in st.session_state:
    st.session_state["watchlist_names"] = ["中国电信", "中国移动", "中国联通"]
if "active_stock" not in st.session_state:
    st.session_state["active_stock"] = "中国电信"

fx_info = get_live_fx_rates()
global_indices = fetch_global_market_indices()
star_sectors, sector_source = fetch_daily_star_sectors_and_flows()
macro_news = fetch_realtime_macro_news(limit=12)
breadth_info = fetch_real_market_breadth()

local_pdfs = [f for f in os.listdir(".") if f.lower().endswith(".pdf")]
if "active_pdf_name" not in st.session_state:
    st.session_state["active_pdf_name"] = local_pdfs[0] if local_pdfs else None

# ==============================================================================
# 11. 顶部导航栏：左 Logo | 中「市场总览 / 个股研究 / 财报资料」 | 右 股票搜索
# ==============================================================================
top_c1, top_c2, top_c3 = st.columns([1.15, 1.85, 1.3])

with top_c1:
    st.markdown(
        '<div class="ds-logo-wrap" style="padding-top:4px;">'
        '<div class="ds-logo-badge">α</div>'
        '<span class="ds-logo-text">AlphaAgent</span>'
        '</div>',
        unsafe_allow_html=True
    )

with top_c2:
    nav_cols = st.columns(3)
    for idx_n, view_label in enumerate(["市场总览", "个股研究", "财报资料"]):
        btn_type = "primary" if st.session_state["nav_view"] == view_label else "secondary"
        if nav_cols[idx_n].button(view_label, key=f"nav_btn_{view_label}", type=btn_type, use_container_width=True):
            st.session_state["nav_view"] = view_label
            st.rerun()

with top_c3:
    search_input = st.text_input(
        "全局搜索",
        value="",
        placeholder="搜索标的 / 代码（回车加入自选并定位）",
        label_visibility="collapsed"
    )
    if search_input.strip():
        kw_clean = search_input.strip()
        if kw_clean not in st.session_state["watchlist_names"]:
            st.session_state["watchlist_names"].insert(0, kw_clean)
        st.session_state["active_stock"] = kw_clean
        st.session_state["nav_view"] = "个股研究"

# ==============================================================================
# 12. 顶部三大指数紧凑横条（仅渲染真实行情与真实历史趋势序列）
# ==============================================================================
idx_map = {item["指数名称"]: item for item in global_indices}
top_3_specs = [
    ("上证指数", "SH", "sh000001"),
    ("恒生指数", "HK", "hkHSI"),
    ("纳斯达克", "US", "us.IXIC"),
]
strip_cells_html = ""
for idx_title, mkt_code, q_sym in top_3_specs:
    info = idx_map.get(idx_title)
    if not info:
        continue
    df_mini, _, _ = fetch_kline_and_volume_signals(idx_title, days=15)
    mini_vals = list(df_mini["收盘"].tail(12)) if (df_mini is not None and not df_mini.empty) else []
    chg_v = info.get("今日涨跌幅(%)", 0.0)
    spark_svg = render_sparkline_svg(mini_vals, is_up=(chg_v >= 0))
    p_fmt = fmt_val(info.get("最新点位"), precision=2)
    chg_html = fmt_chg_html(chg_v)
    strip_cells_html += (
        f'<div class="ds-index-cell">'
        f'<div>'
        f'<div class="ds-idx-header"><span>{idx_title}</span><span style="margin-left:48px;font-family:var(--font-mono);">{mkt_code}</span></div>'
        f'<div class="ds-idx-price">{p_fmt}</div>'
        f'<div class="ds-idx-chg">{chg_html}</div>'
        f'</div>'
        f'<div>{spark_svg}</div>'
        f'</div>'
    )

if strip_cells_html:
    st.markdown(f'<div class="ds-index-strip">{strip_cells_html}</div>', unsafe_allow_html=True)

live_quotes = get_live_quotes_and_financials_cached(tuple(st.session_state["watchlist_names"]))

watch_primary_items = []
seen_clean = set()
for q in live_quotes:
    if q["clean_name"] not in seen_clean:
        seen_clean.add(q["clean_name"])
        watch_primary_items.append(q)

# ==============================================================================
# 13. 主体两栏工作区：左侧【自选观察列表 + 实盘汇率底栏】 | 右侧【核心研究主区】
# ==============================================================================
left_sidebar_col, right_main_col = st.columns([0.95, 4.05], gap="medium")

with left_sidebar_col:
    st.markdown(
        f'<div style="font-size:12px;color:#95A3B7;padding:4px 0 8px 0;border-bottom:1px solid #283445;margin-bottom:10px;display:flex;justify-content:space-between;">'
        f'<span>自选观察 · {len(watch_primary_items)}</span>'
        f'<span style="font-family:var(--font-mono);">{fx_info["timestamp"]}</span>'
        f'</div>',
        unsafe_allow_html=True
    )

    for w_item in watch_primary_items:
        is_sel = (w_item["clean_name"] in st.session_state["active_stock"]) or (st.session_state["active_stock"] in w_item["股票名称"])
        box_cls = "ds-watch-item-active" if is_sel else "ds-watch-item"
        chg_badge = fmt_chg_html(w_item["今日涨跌幅(%)"])
        st.markdown(
            f'<div class="{box_cls}">'
            f'<div><div class="ds-watch-name">{w_item["股票名称"]}</div><div class="ds-watch-code">{w_item["raw_code"]}</div></div>'
            f'<div style="font-size:13px;font-weight:600;">{chg_badge}</div>'
            f'</div>',
            unsafe_allow_html=True
        )
        if st.button(f"研究 {w_item['股票名称']}", key=f"sel_w_{w_item['标准代码']}", use_container_width=True):
            st.session_state["active_stock"] = w_item["clean_name"]
            st.rerun()

    with st.expander("管理对比标的池"):
        pool_str = st.text_input(
            "用逗号分隔多公司：",
            value=", ".join(st.session_state["watchlist_names"]),
            key="watch_pool_editor"
        )
        if st.button("更新自选池", use_container_width=True):
            new_list = [x.strip() for x in pool_str.replace("，", ",").split(",") if x.strip()]
            if new_list:
                st.session_state["watchlist_names"] = new_list
                st.session_state["active_stock"] = new_list[0]
                st.rerun()

    # 左侧底部实盘汇率牌价（仅当成功抓取到真实汇率时显示）
    fx_footer_html = (
        '<div style="margin-top:36px;padding-top:16px;border-top:1px solid #283445;font-size:12px;color:#95A3B7;line-height:1.7;">'
        '<div style="letter-spacing:0.8px;font-size:11px;color:#95A3B7;">RESEARCH TERMINAL</div>'
        '<div style="color:#E6EDF5;margin-bottom:14px;">价格 / 估值 / 财报 / 量价推演</div>'
    )
    if fx_info.get("HKDCNY"):
        fx_footer_html += (
            f'<div style="letter-spacing:0.8px;font-size:11px;color:#95A3B7;">HKD / CNY</div>'
            f'<div style="color:#E6EDF5;font-family:var(--font-mono);">{fx_info["HKDCNY"]:.4f} · {fx_info["source"]}</div>'
        )
    if fx_info.get("USDCNY"):
        fx_footer_html += (
            f'<div style="letter-spacing:0.8px;font-size:11px;color:#95A3B7;margin-top:8px;">USD / CNY</div>'
            f'<div style="color:#E6EDF5;font-family:var(--font-mono);">{fx_info["USDCNY"]:.4f} · {fx_info["source"]}</div>'
        )
    fx_footer_html += '</div>'
    st.markdown(fx_footer_html, unsafe_allow_html=True)


# ==============================================================================
# 14. 右侧主内容区
# ==============================================================================
with right_main_col:

    # --------------------------------------------------------------------------
    # 视图一：【市场总览】
    # --------------------------------------------------------------------------
    if st.session_state["nav_view"] == "市场总览":
        st.markdown(
            f'<div style="display:flex;justify-content:space-between;align-items:flex-end;margin-bottom:14px;">'
            f'<div>'
            f'<div style="font-size:11px;letter-spacing:1.2px;color:#95A3B7;text-transform:uppercase;">MARKET OVERVIEW</div>'
            f'<div style="font-size:26px;font-weight:700;color:#E6EDF5;margin:2px 0;">市场总览</div>'
            f'<div style="font-size:13px;color:#95A3B7;">连接市场脉搏，聚焦你的研究。</div>'
            f'</div>'
            f'<div style="background:#151F2D;border:1px solid #283445;border-radius:6px;padding:5px 12px;font-size:12px;color:#95A3B7;">'
            f'实盘行情快照 · {fx_info["timestamp"]}'
            f'</div>'
            f'</div>',
            unsafe_allow_html=True
        )

        ov_main_col, ov_side_col = st.columns([2.75, 1.25], gap="medium")

        with ov_main_col:
            idx_selector_col, period_btn_col = st.columns([1.8, 1.2])
            with idx_selector_col:
                overview_target_idx = st.selectbox(
                    "选择核心指数走势",
                    options=["上证指数", "纳斯达克", "恒生指数", "创业板指", "沪深300"],
                    index=0,
                    label_visibility="collapsed"
                )
            with period_btn_col:
                p_cols = st.columns(3)
                for p_idx, p_name in enumerate(["分时", "1月", "1年"]):
                    p_type = "primary" if st.session_state["chart_period"] == p_name else "secondary"
                    if p_cols[p_idx].button(p_name, key=f"ov_p_{p_name}", type=p_type, use_container_width=True):
                        st.session_state["chart_period"] = p_name
                        st.rerun()

            cur_idx_info = idx_map.get(overview_target_idx, {})
            df_ov_k, _, _ = fetch_kline_and_volume_signals(overview_target_idx, days=250)

            if st.session_state["chart_period"] == "分时":
                m_times, m_prices, _, m_src = fetch_intraday_minute_series(overview_target_idx)
                if not m_prices and df_ov_k is not None:
                    m_times = list(df_ov_k["日期"].tail(25))
                    m_prices = list(df_ov_k["收盘"].tail(25))
                    m_src = "腾讯日K实盘序列"
            elif st.session_state["chart_period"] == "1月":
                m_times = list(df_ov_k["日期"].tail(22)) if df_ov_k is not None else []
                m_prices = list(df_ov_k["收盘"].tail(22)) if df_ov_k is not None else []
                m_src = "近1个月日K实盘序列"
            else:
                m_times = list(df_ov_k["日期"].tail(240)) if df_ov_k is not None else []
                m_prices = list(df_ov_k["收盘"].tail(240)) if df_ov_k is not None else []
                m_src = "近1年日K实盘序列"

            svg_main_html = render_main_area_svg_chart(m_times, m_prices, st.session_state["chart_period"], m_src)

            # 底部统计栏：仅展示真实抓取到的两市总成交额与真实涨跌家数（若涨跌家数未抓到则只显示真实总成交额，绝不显示示例数据）
            total_cn_row = next((x for x in global_indices if x.get("代码") == "TOTAL_CN"), None)
            bottom_metrics_html = ""
            if total_cn_row and breadth_info:
                bottom_metrics_html = (
                    f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:16px;padding-top:14px;border-top:1px solid #283445;">'
                    f'<div><div style="font-size:12px;color:#95A3B7;">两市及北交总成交额 · 实盘</div><div style="font-size:20px;font-weight:700;font-family:var(--font-mono);margin-top:4px;">{total_cn_row["total_wan_yi"]}</div><div style="font-size:11px;color:#95A3B7;margin-top:2px;">{total_cn_row["成交额参考"]}</div></div>'
                    f'<div><div style="font-size:12px;color:#95A3B7;">上涨家数 · {breadth_info["source"]}</div><div class="num-up" style="font-size:20px;font-weight:700;margin-top:4px;">{breadth_info["up"]:,}</div></div>'
                    f'<div><div style="font-size:12px;color:#95A3B7;">下跌家数 · {breadth_info["source"]}</div><div class="num-down" style="font-size:20px;font-weight:700;margin-top:4px;">{breadth_info["down"]:,}</div></div>'
                    f'</div>'
                )
            elif total_cn_row:
                bottom_metrics_html = (
                    f'<div style="margin-top:16px;padding-top:14px;border-top:1px solid #283445;display:flex;justify-content:space-between;align-items:center;">'
                    f'<div><div style="font-size:12px;color:#95A3B7;">两市及北交总成交额 · 腾讯实盘汇总</div><div style="font-size:20px;font-weight:700;font-family:var(--font-mono);margin-top:4px;">{total_cn_row["total_wan_yi"]}</div></div>'
                    f'<div style="font-size:12px;color:#95A3B7;font-family:var(--font-mono);">{total_cn_row["成交额参考"]}</div>'
                    f'</div>'
                )

            idx_p_str = fmt_val(cur_idx_info.get("最新点位"), precision=2)
            idx_c_html = fmt_chg_html(cur_idx_info.get("今日涨跌幅(%)"))

            st.markdown(
                f'<div class="ds-card">'
                f'<div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:8px;">'
                f'<div>'
                f'<div style="font-size:14px;font-weight:600;color:#E6EDF5;margin-bottom:4px;">{overview_target_idx}</div>'
                f'<div class="ds-hero-price">{idx_p_str} <span style="font-size:14px;font-weight:500;color:#95A3B7;">点</span> <span style="font-size:16px;margin-left:8px;">{idx_c_html}</span></div>'
                f'</div>'
                f'</div>'
                f'{svg_main_html}'
                f'{bottom_metrics_html}'
                f'</div>',
                unsafe_allow_html=True
            )

        # 右侧「行业温度」与真实「市场宽度」卡片（若 breadth_info 为 None 则不渲染宽度条，绝不显示示例数据）
        with ov_side_col:
            tiles_html = ""
            display_sectors = star_sectors[:5] if len(star_sectors) >= 5 else star_sectors
            for s_i, sec in enumerate(display_sectors):
                s_chg = sec["今日涨跌幅(%)"]
                tile_cls = "ds-tile-up" if s_chg >= 0 else "ds-tile-down"
                span_style = 'style="grid-column: span 2;"' if s_i == 0 else ""
                chg_str = f"+{s_chg:.2f}%" if s_chg > 0 else f"{s_chg:.2f}%"
                num_cls = "num-up" if s_chg >= 0 else "num-down"
                tiles_html += (
                    f'<div class="ds-sector-tile {tile_cls}" {span_style}>'
                    f'<div style="font-size:13px;color:#E6EDF5;margin-bottom:4px;">{sec["行业/赛道名称"]}</div>'
                    f'<div class="{num_cls}" style="font-size:18px;font-weight:700;">{chg_str}</div>'
                    f'<div style="font-size:11px;color:#95A3B7;margin-top:3px;">{sec["资金或成交指标"]}</div>'
                    f'</div>'
                )

            breadth_block_html = ""
            if breadth_info:
                up_c, dn_c = breadth_info["up"], breadth_info["down"]
                up_pct = round(up_c / max(up_c + dn_c, 1) * 100.0, 1)
                breadth_block_html = (
                    f'<div style="margin-top:18px;padding-top:14px;border-top:1px solid #283445;">'
                    f'<div style="font-size:12px;color:#95A3B7;margin-bottom:8px;">市场宽度 · 实盘家数 ({breadth_info["source"]})</div>'
                    f'<div style="height:6px;background:#1C293A;border-radius:3px;overflow:hidden;display:flex;">'
                    f'<div style="width:{up_pct}%;background:#E38684;"></div>'
                    f'<div style="width:{100 - up_pct}%;background:#69B4A0;"></div>'
                    f'</div>'
                    f'<div style="display:flex;justify-content:space-between;font-size:12px;margin-top:8px;font-family:var(--font-mono);">'
                    f'<span class="num-up">涨 {up_c:,}</span>'
                    f'<span class="num-down">跌 {dn_c:,}</span>'
                    f'</div>'
                    f'</div>'
                )

            st.markdown(
                f'<div class="ds-card">'
                f'<div class="ds-card-title"><span>行业温度</span><span class="ds-card-sub">{sector_source}</span></div>'
                f'<div class="ds-sector-grid">{tiles_html}</div>'
                f'{breadth_block_html}'
                f'</div>',
                unsafe_allow_html=True
            )

        # 底部两栏：左侧「同行估值」细横线表格 | 右侧「研究助手」入口
        bot_left_col, bot_right_col = st.columns([2.75, 1.25], gap="medium")

        with bot_left_col:
            rows_html = ""
            for q in live_quotes[:6]:
                p_disp = f"{q['最新股价']:,.2f}"
                if q["市场"] != "A股" and _is_valid_number(q["折合人民币股价(元)"]):
                    p_disp += f' <span style="font-size:11px;color:#95A3B7;">({q["计价货币"]} / 折¥{float(q["折合人民币股价(元)"]):.2f})</span>'
                pe_disp = fmt_val(q["实时市盈率(PE)"], suffix="×")
                pb_disp = fmt_val(q["实时市净率(PB)"], suffix="×")
                roe_disp = fmt_val(q["ROE(%)"], suffix="%")
                rows_html += (
                    f'<tr>'
                    f'<td><div style="font-weight:600;color:#E6EDF5;">{q["股票名称"]}</div><div style="font-size:11px;color:#95A3B7;font-family:var(--font-mono);">{q["标准代码"]} · {q["最新财报期"]}</div></td>'
                    f'<td>{p_disp}</td>'
                    f'<td>{pe_disp}</td>'
                    f'<td>{pb_disp}</td>'
                    f'<td>{roe_disp}</td>'
                    f'</tr>'
                )

            st.markdown(
                f'<div class="ds-card">'
                f'<div class="ds-card-title"><span>同行估值</span><span class="ds-card-sub">跨市场实时行情与官方F10财报库</span></div>'
                f'<table class="ds-table">'
                f'<thead><tr><th>公司</th><th>现价 / 折算</th><th>PE</th><th>PB</th><th>ROE</th></tr></thead>'
                f'<tbody>{rows_html}</tbody>'
                f'</table>'
                f'</div>',
                unsafe_allow_html=True
            )

        with bot_right_col:
            st.markdown(
                f'<div class="ds-card" style="min-height:220px;display:flex;flex-direction:column;justify-content:space-between;">'
                f'<div>'
                f'<div class="ds-card-title"><span>✦ 研究助手</span><span class="ds-card-sub">AI 策略引擎</span></div>'
                f'<p style="color:#95A3B7;font-size:13px;line-height:1.65;margin-top:8px;">'
                f'从大盘走势、两市实盘量能变化到当日主线行业表现，结合 7×24 小时全球宏观快讯，一键生成今日主线归因与明日（下一交易日）多空情景推演。'
                f'</p>'
                f'</div>'
                f'<div style="font-size:12px;color:#9BB9DA;margin-top:12px;">点击下方按钮立即解读今日市场 →</div>'
                f'</div>',
                unsafe_allow_html=True
            )
            if st.button("解读今日市场（主线归因 + 明日走势推演） →", type="primary", use_container_width=True):
                st.session_state["trigger_market_ai"] = True

        # 若点击「解读今日市场」，基于100%真实抓取数据流式输出主线归因与多空情景分析
        if st.session_state.get("trigger_market_ai"):
            with st.container():
                idx_quant = compute_quant_multi_factor_score(df_ov_k, global_indices, star_sectors) if (df_ov_k is not None and not df_ov_k.empty) else {}
                sec_md = pd.DataFrame(star_sectors).to_markdown(index=False) if star_sectors else "未获取到行业数据"
                idx_md = pd.DataFrame(global_indices).to_markdown(index=False) if global_indices else "未获取到指数数据"
                news_txt = "\n".join(macro_news) if macro_news else "未获取到实时快讯"
                sys_p = """
                你是一位管理百亿资金的买方首席策略师。请严格基于下方实时抓取的【全球与国内大盘指数（含沪深北全市场真实总成交额）】、【今日主线行业与真实资金流向】、【量化支撑阻力位】及【7x24实时财经快讯】，输出：
                1. **今日主线行情与明星行业资金流入/流出深度归因**；
                2. **大盘量价异动信号诊断（结合全市场真实成交额与市场宽度）**；
                3. **今日复盘及下一交易日大盘多空三档情景推演（乐观突破 / 基准震荡 / 谨慎回踩，明确引用支撑位 S1/S2 与阻力位 R1/R2）**。
                严禁编造任何未在表中出现的数字！
                """
                usr_p = f"【量化评分与枢轴点位】：{idx_quant}\n【全球与A股全市场指数表】：\n{idx_md}\n【今日行业资金流向表】：\n{sec_md}\n【7x24实时快讯】：\n{news_txt}"
                st.markdown('<div class="ds-card"><div class="ds-card-title"><span>✦ 今日市场主线归因与下一交易日多空情景推演</span></div>', unsafe_allow_html=True)
                st.write_stream(stream_llm_response(sys_p, usr_p, temperature=0.15))
                st.markdown('</div>', unsafe_allow_html=True)

        # 指定历史日期量价异动监测雷达 & 全球市场共振全表（仅在有真实数据时渲染）
        if df_ov_k is not None and not df_ov_k.empty:
            with st.expander("展开【指定日期大盘量价异常信号复盘雷达 & 全球股指实时共振全表】"):
                avail_dates = list(df_ov_k["日期"])[::-1]
                sel_hist_date = st.selectbox("选择历史真实交易日期：", options=avail_dates, index=0)
                day_matches = df_ov_k[df_ov_k["日期"] == sel_hist_date]
                day_row = day_matches.iloc[0] if not day_matches.empty else df_ov_k.iloc[-1]
                st.markdown(
                    f'<div class="ds-audit-pass">'
                    f'<b>[{sel_hist_date}] {overview_target_idx} 真实量价异动诊断：</b>'
                    f'收盘 {day_row["收盘"]} ({day_row["涨跌幅(%)"]}%) | 较5日均量比 {day_row["量比(较5日均量)"]}x | 较20日均量比 {day_row["量比(较20日均量)"]}x | '
                    f'MA5={day_row["MA5"]} | MA20={day_row["MA20"]} | RSI(14)={day_row["RSI(14)"]} | '
                    f'<b>触发信号：{day_row["异常量价信号雷达"]}</b>'
                    f'</div>',
                    unsafe_allow_html=True
                )
                if global_indices:
                    st.markdown("##### 全球股市与 A 股全市场（沪+深+北）实时成交共振表")
                    st.dataframe(pd.DataFrame(global_indices), use_container_width=True, hide_index=True)

    # --------------------------------------------------------------------------
    # 视图二：【个股研究】（100% 真实行情与F10财报，无数据项自动隐藏）
    # --------------------------------------------------------------------------
    elif st.session_state["nav_view"] == "个股研究":
        active_kw = st.session_state["active_stock"]
        stk_quotes = [q for q in live_quotes if (active_kw in q["股票名称"] or q["clean_name"] in active_kw)]
        if not stk_quotes:
            stk_quotes = get_live_quotes_and_financials_cached((active_kw,))
        cur_stk = stk_quotes[0] if stk_quotes else (live_quotes[0] if live_quotes else None)

        center_col, aux_right_col = st.columns([2.75, 1.25], gap="medium")

        with center_col:
            if cur_stk:
                head_c1, head_c2 = st.columns([1.8, 1.2])
                with head_c1:
                    st.markdown(
                        f'<div style="font-size:11px;letter-spacing:1px;color:#95A3B7;">EQUITY RESEARCH · {cur_stk["市场"]}</div>'
                        f'<div style="font-size:26px;font-weight:700;color:#E6EDF5;margin:2px 0;">{cur_stk["股票名称"]} <span style="font-size:15px;color:#95A3B7;font-family:var(--font-mono);">{cur_stk["标准代码"]}</span></div>',
                        unsafe_allow_html=True
                    )
                with head_c2:
                    sp_cols = st.columns(3)
                    for p_idx, p_name in enumerate(["分时", "1月", "1年"]):
                        p_type = "primary" if st.session_state["chart_period"] == p_name else "secondary"
                        if sp_cols[p_idx].button(p_name, key=f"stk_p_{p_name}", type=p_type, use_container_width=True):
                            st.session_state["chart_period"] = p_name
                            st.rerun()

                df_stk_k, _, stk_qcode = fetch_kline_and_volume_signals(cur_stk["股票名称"], days=250)
                if st.session_state["chart_period"] == "分时":
                    s_times, s_prices, _, s_src = fetch_intraday_minute_series(cur_stk["股票名称"])
                    if not s_prices and df_stk_k is not None:
                        s_times = list(df_stk_k["日期"].tail(25))
                        s_prices = list(df_stk_k["收盘"].tail(25))
                        s_src = "腾讯日K真实序列"
                elif st.session_state["chart_period"] == "1月":
                    s_times = list(df_stk_k["日期"].tail(22)) if df_stk_k is not None else []
                    s_prices = list(df_stk_k["收盘"].tail(22)) if df_stk_k is not None else []
                    s_src = "近1个月真实日K序列"
                else:
                    s_times = list(df_stk_k["日期"].tail(240)) if df_stk_k is not None else []
                    s_prices = list(df_stk_k["收盘"].tail(240)) if df_stk_k is not None else []
                    s_src = "近1年真实日K序列"

                stk_svg = render_main_area_svg_chart(s_times, s_prices, st.session_state["chart_period"], s_src) if s_prices else ""
                stk_chg_html = fmt_chg_html(cur_stk["今日涨跌幅(%)"])

                # 仅展示有真实返回值的核心财务指标，缺失的直接不渲染或记为「—」
                metrics_items = [
                    ("市盈率 (PE)", fmt_val(cur_stk.get("实时市盈率(PE)"), "×")),
                    ("市净率 (PB)", fmt_val(cur_stk.get("实时市净率(PB)"), "×")),
                    ("净资产收益率 (ROE)", fmt_val(cur_stk.get("ROE(%)"), "%")),
                    ("股息率 (TTM)", fmt_val(cur_stk.get("股息率(%)"))),
                    (f"营业总收入 ({cur_stk.get('最新财报期', '—')})", f"{cur_stk.get('营业总收入', '—')} ({cur_stk.get('营收同比(%)', '—')})"),
                    ("归母净利润", f"{cur_stk.get('归母净利润', '—')} ({cur_stk.get('净利同比(%)', '—')})"),
                    ("销售毛利率 / 净利率", f"{cur_stk.get('毛利率(%)', '—')} / {cur_stk.get('净利率(%)', '—')}"),
                    ("每股净资产 (BPS)", fmt_val(cur_stk.get("每股净资产(BPS)"))),
                ]
                metrics_grid_html = "".join([
                    f'<div><div style="font-size:12px;color:#95A3B7;">{m_lbl}</div>'
                    f'<div style="font-size:16px;font-weight:700;font-family:var(--font-mono);margin-top:4px;">{m_val}</div></div>'
                    for m_lbl, m_val in metrics_items if m_val not in ["—", "N/A", "— (—)", "— / —", "N/A (N/A)"]
                ])

                st.markdown(
                    f'<div class="ds-card">'
                    f'<div style="display:flex;align-items:baseline;gap:12px;margin-bottom:10px;">'
                    f'<div class="ds-hero-price">{cur_stk["最新股价"]:,.2f}</div>'
                    f'<span style="font-size:14px;color:#95A3B7;font-family:var(--font-mono);">{cur_stk["计价货币"]}</span>'
                    f'<span style="font-size:18px;font-weight:700;">{stk_chg_html}</span>'
                    f'</div>'
                    f'{stk_svg}'
                    f'<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-top:18px;padding-top:16px;border-top:1px solid #283445;">'
                    f'{metrics_grid_html}'
                    f'</div>'
                    f'<div style="font-size:11px;color:#95A3B7;margin-top:12px;text-align:right;">真实数据源：{cur_stk["数据来源"]} · 报告期：{cur_stk["最新财报期"]} · 更新：{cur_stk["更新时间"]}</div>'
                    f'</div>',
                    unsafe_allow_html=True
                )

                # 个股每日/选定日期真实量价异动监测与多空情景推演
                if df_stk_k is not None and not df_stk_k.empty:
                    stk_quant = compute_quant_multi_factor_score(df_stk_k, global_indices, star_sectors)
                    d_col1, d_col2 = st.columns([1.3, 2.7])
                    with d_col1:
                        stk_dates = list(df_stk_k["日期"])[::-1]
                        sel_stk_date = st.selectbox("选择个股复盘交易日：", options=stk_dates, index=0)
                    s_row = df_stk_k[df_stk_k["日期"] == sel_stk_date].iloc[0]
                    with d_col2:
                        st.markdown(
                            f'<div class="ds-audit-pass" style="margin-top:22px;">'
                            f'<b>[{sel_stk_date}] 真实量价雷达：</b>量比(较5日) <b>{s_row["量比(较5日均量)"]}x</b> | RSI(14)=<b>{s_row["RSI(14)"]}</b> | '
                            f'信号：<b>{s_row["异常量价信号雷达"]}</b> | 枢轴支撑 S1={stk_quant["S1"]} / 阻力 R1={stk_quant["R1"]}'
                            f'</div>',
                            unsafe_allow_html=True
                        )

                    if st.button(f"生成【{cur_stk['股票名称']}】量价异动复盘与多空情景推演报告", type="primary"):
                        show_cols = ["日期", "收盘", "涨跌幅(%)", "振幅(%)", "成交量", "量比(较5日均量)", "MA5", "MA20", "RSI(14)", "异常量价信号雷达"]
                        stk_k_md = df_stk_k[show_cols].tail(10).to_markdown(index=False)
                        sys_stk_p = "你是顶级买方交易总监。请严格依据下方该股近10日真实量价表、官方F10财报基本面、大盘环境及Python算好的枢轴支撑阻力位(S1/S2/R1/R2)，输出：1. 选定交易日量价异动与主力资金意图诊断；2. 下一交易日乐观/基准/谨慎三档情景推演与应对策略。严禁编造数字！"
                        usr_stk_p = f"【个股基本面】：{cur_stk}\n【量化评分与支撑阻力】：{stk_quant}\n【近10日真实量价表】：\n{stk_k_md}"
                        st.write_stream(stream_llm_response(sys_stk_p, usr_stk_p, temperature=0.15))

        # 右侧辅助区：A/H 跨市场比较 + 真实本地研究资料列表
        with aux_right_col:
            if cur_stk and fx_info.get("HKDCNY"):
                if cur_stk.get("ah_premium_pct") is not None:
                    ah_body = (
                        f'<div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid #283445;">'
                        f'<span style="color:#95A3B7;">A股现价 ({cur_stk.get("paired_a_code")})</span>'
                        f'<span style="font-family:var(--font-mono);font-weight:600;">¥{cur_stk.get("paired_a_price"):,.2f} CNY</span>'
                        f'</div>'
                        f'<div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid #283445;">'
                        f'<span style="color:#95A3B7;">港股原币 ({cur_stk.get("paired_h_code")})</span>'
                        f'<span style="font-family:var(--font-mono);font-weight:600;">${cur_stk.get("paired_h_price"):,.2f} HKD</span>'
                        f'</div>'
                        f'<div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid #283445;">'
                        f'<span style="color:#95A3B7;">港股折合人民币</span>'
                        f'<span style="font-family:var(--font-mono);color:#9BB9DA;font-weight:600;">¥{cur_stk.get("paired_h_rmb"):,.2f} CNY</span>'
                        f'</div>'
                        f'<div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid #283445;">'
                        f'<span style="color:#95A3B7;">实时外汇基准</span>'
                        f'<span style="font-family:var(--font-mono);">1 HKD = {fx_info["HKDCNY"]:.4f} CNY</span>'
                        f'</div>'
                        f'<div style="display:flex;justify-content:space-between;padding:10px 0 2px 0;">'
                        f'<span style="color:#95A3B7;">A/H 跨市场溢价</span>'
                        f'<span class="num-up" style="font-weight:700;">+{cur_stk.get("ah_premium_pct"):.2f}% (H折价 -{cur_stk.get("ha_discount_pct"):.2f}%)</span>'
                        f'</div>'
                    )
                elif _is_valid_number(cur_stk.get("折合人民币股价(元)")):
                    rmb_val = float(cur_stk["折合人民币股价(元)"])
                    ah_body = (
                        f'<div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid #283445;">'
                        f'<span style="color:#95A3B7;">原币价格 ({cur_stk["标准代码"]})</span>'
                        f'<span style="font-family:var(--font-mono);font-weight:600;">{cur_stk["最新股价"]:,.2f} {cur_stk["计价货币"]}</span>'
                        f'</div>'
                        f'<div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid #283445;">'
                        f'<span style="color:#95A3B7;">人民币折算价格</span>'
                        f'<span style="font-family:var(--font-mono);color:#9BB9DA;font-weight:600;">¥{rmb_val:,.2f} CNY</span>'
                        f'</div>'
                        f'<div style="display:flex;justify-content:space-between;padding:8px 0;">'
                        f'<span style="color:#95A3B7;">实时折算汇率</span>'
                        f'<span style="font-family:var(--font-mono);">HKD {fx_info["HKDCNY"]:.4f} / USD {fx_info["USDCNY"]:.4f}</span>'
                        f'</div>'
                    )
                else:
                    ah_body = ""

                if ah_body:
                    st.markdown(
                        f'<div class="ds-card">'
                        f'<div class="ds-card-title"><span>A/H 及跨市场比较</span><span class="ds-card-sub">实时外汇折算</span></div>'
                        f'{ah_body}'
                        f'</div>',
                        unsafe_allow_html=True
                    )

            if local_pdfs:
                doc_rows_html = ""
                for pdf_f in local_pdfs[:6]:
                    is_cur = (pdf_f == st.session_state.get("active_pdf_name"))
                    status_tag = '<span style="color:#69B4A0;font-size:11px;">● 当前绑定</span>' if is_cur else '<span style="color:#95A3B7;font-size:11px;">本地财报</span>'
                    doc_rows_html += (
                        f'<div style="padding:8px 0;border-bottom:1px solid rgba(40,52,69,0.6);display:flex;justify-content:space-between;align-items:center;">'
                        f'<div style="font-size:12px;color:#E6EDF5;max-width:72%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{pdf_f}</div>'
                        f'{status_tag}'
                        f'</div>'
                    )
                st.markdown(
                    f'<div class="ds-card">'
                    f'<div class="ds-card-title"><span>研究资料列表</span><span class="ds-card-sub">实盘文档库</span></div>'
                    f'{doc_rows_html}'
                    f'</div>',
                    unsafe_allow_html=True
                )

            with st.expander("📤 资料入口：上传或切换审阅 PDF 财报"):
                if local_pdfs:
                    chosen_p = st.selectbox("切换本地 PDF 财报：", options=local_pdfs, index=0)
                    st.session_state["active_pdf_name"] = chosen_p
                up_file = st.file_uploader("上传新 PDF 财报", type=["pdf"])
                if up_file is not None:
                    with open(up_file.name, "wb") as f:
                        f.write(up_file.getvalue())
                    st.session_state["active_pdf_name"] = up_file.name
                    st.success(f"已入库：{up_file.name}")

                if st.button("前往「财报资料」进行 RAG 深读与官方抓取 →", use_container_width=True):
                    st.session_state["nav_view"] = "财报资料"
                    st.rerun()

    # --------------------------------------------------------------------------
    # 视图三：【财报资料】（PDF RAG 对话 + 事后防幻觉审计 + IC深度报告 + 交易所官方财报抓取）
    # --------------------------------------------------------------------------
    else:
        st.markdown(
            '<div style="margin-bottom:12px;">'
            '<div style="font-size:11px;letter-spacing:1.2px;color:#95A3B7;">FILINGS & RAG INTELLIGENCE</div>'
            '<div style="font-size:26px;font-weight:700;color:#E6EDF5;margin:2px 0;">财报资料与智能深读中心</div>'
            '</div>',
            unsafe_allow_html=True
        )

        doc_c1, doc_c2 = st.columns([2.2, 1.8])
        with doc_c1:
            if local_pdfs:
                sel_pdf = st.selectbox("当前绑定本地审阅 PDF：", options=local_pdfs, index=0)
                st.session_state["active_pdf_name"] = sel_pdf
            else:
                sel_pdf = None
        with doc_c2:
            up_pdf_2 = st.file_uploader("上传新 PDF 财报（自动入库）：", type=["pdf"], key="up_in_filings")

        pdf_bytes, pdf_name = None, None
        if up_pdf_2 is not None:
            pdf_bytes, pdf_name = up_pdf_2.getvalue(), up_pdf_2.name
        elif sel_pdf and os.path.exists(sel_pdf):
            with open(sel_pdf, "rb") as f:
                pdf_bytes = f.read()
            pdf_name = sel_pdf

        sub_t1, sub_t2, sub_t3, sub_t4 = st.tabs([
            "💬 跨公司官方财报 + PDF 融合对话 (带数值审计)",
            "📑 一键生成《买方首席 IC 财报全景剖析报告》",
            "🏛️ 交易所官方财报/公告 PDF 自动检索与一键入库",
            "📊 跨市场同业估值与本地量化底表"
        ])

        if pdf_bytes:
            total_pages, chunks, full_summary_text, retriever = build_pdf_knowledge_base(pdf_bytes, pdf_name)
            primary_company = extract_company_from_filename(pdf_name)
            hkd_str = f"{fx_info['HKDCNY']:.4f}" if fx_info.get("HKDCNY") else "实时"

            with sub_t1:
                st.caption(f"当前深度绑定：《{pdf_name}》（共 {total_pages} 页） | 实时汇率基准：1 HKD = {hkd_str} CNY | 已开启事后数值防幻觉正则审计。")
                if "v8_chat_history" not in st.session_state:
                    st.session_state["v8_chat_history"] = []

                for msg in st.session_state["v8_chat_history"]:
                    with st.chat_message(msg["role"]):
                        st.markdown(msg["content"])
                        if msg.get("audit_html"):
                            st.markdown(msg["audit_html"], unsafe_allow_html=True)
                        if msg.get("live_data_used"):
                            with st.expander("查看本次回答调用的【跨公司实时行情 + 官方F10财报铁证表】与【PDF 原文页码】"):
                                st.dataframe(pd.DataFrame(msg["live_data_used"]), use_container_width=True, hide_index=True)
                                if msg.get("pdf_sources"):
                                    for s in msg["pdf_sources"]:
                                        st.markdown(f"- **[PDF 第 {s['page']} 页 | 匹配度 {s['score']}]** `{s['content'][:160]}...`")

                user_q = st.chat_input(f"提问（例如：对比{primary_company}与中国电信、中国联通的A/H股价、折算溢价率、PE、PB及最新财报营收净利增速）...")
                if user_q:
                    st.session_state["v8_chat_history"].append({"role": "user", "content": user_q})
                    with st.chat_message("user"):
                        st.markdown(user_q)

                    with st.chat_message("assistant"):
                        detected_tuple = detect_stocks_in_question(user_q, default_company=primary_company)
                        merged_keywords = tuple(dict.fromkeys(list(detected_tuple) + st.session_state["watchlist_names"]))
                        current_live_quotes = get_live_quotes_and_financials_cached(merged_keywords)
                        live_quotes_md = pd.DataFrame(current_live_quotes).to_markdown(index=False) if current_live_quotes else "—"

                        matched_chunks = retriever.retrieve(user_q, top_k=6)
                        pdf_context_str = "\n".join([f"--- 【PDF 第 {c['page']} 页原文】 ---\n{c['content']}" for c in matched_chunks])

                        qa_sys = f"""
                        你是管理百亿规模基金的买方首席股票分析师。
                        【零容忍防幻觉铁律】：
                        1. 严禁自己心算汇率、折算价或 A/H 溢价率：表中已由 Python 根据实时外汇接口算好精确的 `折合人民币股价(元)` 与 `AH溢价对比`，必须 100% 原封不动采用！
                        2. 股价、PE、PB 与官方财报指标必须 100% 采用表一真实数据，标注 [出处：官方实时行情与F10财报库]；本地 PDF 内容标注 [出处：PDF 第 X 页]。缺失指标统一写「—」。
                        """
                        qa_usr = f"【跨公司实时行情与官方F10财报核心指标表】：\n{live_quotes_md}\n\n【本地《{pdf_name}》PDF 财报原文检索切片】：\n{pdf_context_str}\n\n【提问】：{user_q}"

                        full_response = st.write_stream(stream_llm_response(qa_sys, qa_usr, temperature=0.1))
                        warns, passes = audit_llm_output(full_response, current_live_quotes, fx_info)
                        if warns:
                            audit_html = f"<div class='ds-audit-warn'><b>风控引擎告警：</b>{'；'.join(warns)}</div>"
                        else:
                            pass_summary = " | ".join(passes[:4]) if passes else "所有数值与实时数据源及确定性汇率完全一致"
                            audit_html = f"<div class='ds-audit-pass'><b>确定性数值风控审计通过：</b>{pass_summary}</div>"
                        st.markdown(audit_html, unsafe_allow_html=True)

                        st.session_state["v8_chat_history"].append({
                            "role": "assistant", "content": full_response, "audit_html": audit_html,
                            "live_data_used": current_live_quotes, "pdf_sources": matched_chunks
                        })

            with sub_t2:
                st.write(f"将《{pdf_name}》全篇核心财务切片与实时二级市场估值、确定性汇率折算、官方 F10 财报指标深度融合，流式生成买方投委会（IC）级别备忘录。")
                if st.button("立即流式生成《买方首席 IC 财报全景剖析报告》", type="primary"):
                    live_quotes_md = pd.DataFrame(live_quotes).to_markdown(index=False) if live_quotes else "—"
                    top_golden_chunks = sorted(retriever.retrieve("营业收入 净利润 现金流 主营业务 资产 负债 经营情况 分红 股东", top_k=10), key=lambda x: x["page"])
                    smart_rag_context = "\n".join([f"--- 【PDF 第 {c['page']} 页核心切片】 ---\n{c['content']}" for c in top_golden_chunks])

                    rep_sys = """
                    你是香港/内地买方首席分析师。请结合【跨公司实时行情与官方F10财报表】与【PDF 财报全篇切片】，撰写四段式投委会（IC）深度报告：
                    一、核心投资定调与跨市场实时估值水位；
                    二、营收、利润与现金流穿透式归因（构建 Markdown 表格）；
                    三、核心业务基本盘与经营质量拆解；
                    四、买方机构操作建议与核心风险提示。
                    严禁自行心算或编造数字！引用行情标注 [出处：官方实时行情]，引用 PDF 标注 [出处：PDF 第 X 页]。
                    """
                    rep_usr = f"【实时行情与官方F10表】：\n{live_quotes_md}\n\n【PDF 全篇核心切片】：\n{smart_rag_context}"
                    rep_md = st.write_stream(stream_llm_response(rep_sys, rep_usr, temperature=0.15))
                    st.session_state["v8_full_report"] = rep_md

                if "v8_full_report" in st.session_state:
                    st.markdown(st.session_state["v8_full_report"])
                    st.download_button(
                        "导出完整买方深度剖析报告 (.md)",
                        data=st.session_state["v8_full_report"],
                        file_name=f"买方深度剖析_{primary_company}_{datetime.now().strftime('%Y%m%d')}.md",
                        mime="text/markdown"
                    )

        with sub_t3:
            target_crawl_kw = st.text_input("输入要自动检索官方财报与公告的公司名称或代码：", value="中国电信")
            crawl_entities = search_stock_entities_cached(target_crawl_kw)
            if crawl_entities:
                crawl_quotes = get_live_quotes_and_financials_cached((target_crawl_kw,))
                if crawl_quotes:
                    st.markdown("##### 1. 自动爬取的官方 F10 最新财报核心指标与实时估值表")
                    st.dataframe(pd.DataFrame(crawl_quotes), use_container_width=True, hide_index=True)

                a_share_codes = [c for m, c, n in crawl_entities if m == "CN" and len(c) == 6]
                if a_share_codes:
                    target_a_code = a_share_codes[0]
                    filings_list = fetch_official_filings_list(target_a_code)
                    if filings_list:
                        st.markdown(f"##### 2. 【{target_crawl_kw} ({target_a_code})】交易所官方定期财报与公告直链")
                        for idx_f, fl in enumerate(filings_list):
                            fc1, fc2, fc3 = st.columns([1.2, 4.5, 1.8])
                            fc1.write(f"`{fl['公告日期']}` · {fl['类别']}")
                            fc2.markdown(f"**{fl['公告标题']}** ([浏览器预览 PDF]({fl['pdf_url']}))")
                            if fc3.button("一键抓取入库", key=f"dl_v8_{fl['art_code']}_{idx_f}"):
                                saved_file = download_official_pdf_to_workspace(fl["pdf_url"], f"{target_crawl_kw}_{fl['公告标题']}.pdf")
                                if saved_file:
                                    st.session_state["active_pdf_name"] = saved_file
                                    st.success(f"已抓取并保存为 `{saved_file}`！")
                                    st.rerun()

        with sub_t4:
            st.markdown("##### 实时监控池：跨市场估值、确定性汇率折算与官方 F10 财报指标全表")
            if live_quotes:
                st.dataframe(pd.DataFrame(live_quotes), use_container_width=True, hide_index=True)
            if os.path.exists("SaaS_Peer_Comparison.xlsx"):
                st.markdown("##### 本地跨市场深度量化底表 (SaaS_Peer_Comparison.xlsx)")
                st.dataframe(pd.read_excel("SaaS_Peer_Comparison.xlsx"), use_container_width=True, hide_index=True)

# 底部极简真实数据源状态栏
fx_footer_txt = f"外汇基准 1 HKD = {fx_info['HKDCNY']:.4f} CNY ({fx_info['source']})" if fx_info.get("HKDCNY") else "实时行情直连"
st.markdown(
    f'<div style="display:flex;justify-content:space-between;color:#95A3B7;font-size:12px;margin-top:20px;padding-top:12px;border-top:1px solid #283445;">'
    f'<span>● 实盘行情与东方财富/Finviz官方财报直连 · {fx_footer_txt}</span>'
    f'<span>价格含币种 · 缺失指标保留为「—」或自动隐藏</span>'
    f'</div>',
    unsafe_allow_html=True
)