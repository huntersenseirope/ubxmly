# ==============================================================================
# 第1课（全网网罗全市场版）：输入一个名字，自动穿透 A 股与港股，有几个输出几个！
# ==============================================================================

import os
import re
import time
import urllib.parse
import requests
from bs4 import BeautifulSoup
import pandas as pd
import akshare as ak

# 设置国内域名直连白名单 (消除 VPN 代理干扰)
os.environ["NO_PROXY"] = "sinajs.cn,sina.com.cn,eastmoney.com,10jqka.com.cn,baidu.com"
os.environ["no_proxy"] = "sinajs.cn,sina.com.cn,eastmoney.com,10jqka.com.cn,baidu.com"

try:
    from curl_cffi import requests as cf_requests
    USE_CHROME_IMPERSONATE = True
except ImportError:
    USE_CHROME_IMPERSONATE = False


# ------------------------------------------------------------------------------
# 核心升级：模糊搜索并网罗所有匹配的 A 股和港股正股
# ------------------------------------------------------------------------------
def search_all_matched_stocks(user_input):
    """
    升级版搜索过滤层：
    1. 自动拦截 ETF、杠杆、做多做空基金代码（除非用户显式输入 ETF 关键字）。
    2. 自动过滤港股人民币双柜台代码（踢掉所有 8 开头的港股）。
    """
    clean_input = user_input.strip()
    
    # 如果用户直接输入了纯美股代码
    if clean_input.isascii() and clean_input.replace(".", "").replace("-", "").isalpha():
        return [("US", clean_input.upper(), clean_input.upper())]
        
    encoded_key = urllib.parse.quote(clean_input)
    search_url = f"https://suggest3.sinajs.cn/suggest/key={encoded_key}"
    headers = {
        "Referer": "https://finance.sina.com.cn/",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0.0.0"
    }
    
    matched_results = []
    try:
        session = requests.Session()
        session.trust_env = False
        resp = session.get(search_url, headers=headers, timeout=5)
        content = resp.text.split('"')[1]
        
        if content:
            for m in content.split(';'):
                fields = m.split(',')
                if len(fields) < 5:
                    continue
                m_type = fields[1]
                code = fields[2].upper()
                name = fields[4].strip()
                
                # ---------------------------------------------------------
                # 【防噪过滤网 1】：拦截 ETF 与杠杆/反向衍生品
                # ---------------------------------------------------------
                noise_keywords = ["ETF", "杠杆", "做多", "做空", "每日", "指数", "LEVERAGED", "INVERSE", "PROSHARES", "DIREXION"]
                is_etf_or_noise = any(kw in name.upper() for kw in noise_keywords)
                # 如果用户自己搜的词里面没有包含“ETF”，但搜索结果里带了 ETF/杠杆，直接跳过！
                if is_etf_or_noise and "ETF" not in clean_input.upper():
                    continue

                # ---------------------------------------------------------
                # 【防噪过滤网 2】：过滤港股人民币双柜台（踢掉 8 开头的港股）
                # ---------------------------------------------------------
                if m_type == "31" and code.startswith("8"):
                    continue  # 自动忽略如 82318、81810 等人民币计价柜台
                
                # 过滤垃圾数据（港股试验品、美股粉单）
                if m_type == "31" and (code.startswith("0433") or name.endswith("-T") or name.endswith("-Ｔ")):
                    continue
                if m_type == "41" and len(code) == 5 and code.endswith(("Y", "F")):
                    continue
                if m_type not in ["11", "31", "41"]:
                    continue
                    
                market_map = {"11": "CN", "31": "HK", "41": "US"}
                curr_market = market_map[m_type]
                
                base_name = re.sub(r"(-W|-Ｗ|-SW|-R|集团|股份|控股|\(ADR\))", "", name)
                if clean_input in name or clean_input in base_name or name in clean_input:
                    item_tuple = (curr_market, code, name)
                    if item_tuple not in matched_results:
                        matched_results.append(item_tuple)
                        
    except Exception as e:
        print(f"⚠️ 搜索异常: {e}")
        
    if not matched_results:
        matched_results = [("US", clean_input.upper(), clean_input)]
        
    return matched_results


# ------------------------------------------------------------------------------
# 模块 2：美股实时抓取通道（华尔街 Finviz）
# ------------------------------------------------------------------------------
def parse_finviz_value(val_str, is_market_cap=False):
    if not val_str or val_str in ["-", "N/A"]:
        return None
    clean_str = val_str.replace(",", "").strip()
    try:
        if is_market_cap:
            if clean_str.endswith("B"):
                return round(float(clean_str[:-1]) * 10, 2)
            elif clean_str.endswith("T"):
                return round(float(clean_str[:-1]) * 10000, 2)
            elif clean_str.endswith("M"):
                return round(float(clean_str[:-1]) * 0.01, 2)
        match = re.search(r"[-+]?\d+(?:\.\d+)?", clean_str)
        return round(float(match.group(0)), 2) if match else None
    except ValueError:
        return None

def scrape_us_stock(ticker, cn_name):
    finviz_ticker = ticker.replace(".", "-")
    url = f"https://finviz.com/quote.ashx?t={finviz_ticker}"
    print(f"🇺🇸 [美股通道] 正在抓取 {cn_name} ({ticker}) ...")
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0.0.0", "Referer": "https://finviz.com/"}
    try:
        resp = cf_requests.get(url, headers=headers, impersonate="chrome", timeout=15) if USE_CHROME_IMPERSONATE else requests.get(url, headers=headers, timeout=15)
        if resp.status_code != 200:
            return None
        soup = BeautifulSoup(resp.text, "html.parser")
        tables = soup.find_all("table", class_="snapshot-table2")
        raw = {}
        for t in tables:
            for row in t.find_all("tr"):
                cells = row.find_all("td")
                for i in range(0, len(cells) - 1, 2):
                    raw[cells[i].get_text(strip=True)] = cells[i + 1].get_text(strip=True)
                    
        rev_growth = raw.get("Sales Y/Y TTM") if raw.get("Sales Y/Y TTM", "-") != "-" else raw.get("Sales Q/Q", "-")
        return {
            "市场": "美股(US)",
            "股票代码": ticker,
            "公司名称": cn_name,
            "最新股价": parse_finviz_value(raw.get("Price")),
            "市值(亿)": parse_finviz_value(raw.get("Market Cap"), is_market_cap=True),
            "市盈率(PE)": parse_finviz_value(raw.get("P/E")),
            "市销率(PS)": parse_finviz_value(raw.get("P/S")),
            "营收增速(%)": parse_finviz_value(rev_growth),
            "毛利率(%)": parse_finviz_value(raw.get("Gross Margin")),
            "营业利润率(%)": parse_finviz_value(raw.get("Oper. Margin")),
            "净利率(%)": parse_finviz_value(raw.get("Profit Margin")),
            "ROE(%)": parse_finviz_value(raw.get("ROE")),
        }
    except Exception:
        return None


# ------------------------------------------------------------------------------
# 模块 3：A股 & 港股实时抓取通道
# ------------------------------------------------------------------------------
def get_sina_live_price(market, code):
    try:
        symbol = f"{'sz' if code.startswith(('0','3')) else 'sh'}{code}" if market == "CN" else f"hk{code}"
        session = requests.Session()
        session.trust_env = False
        resp = session.get(f"https://hq.sinajs.cn/list={symbol}", headers={"Referer": "https://finance.sina.com.cn/"}, timeout=5)
        fields = resp.text.split('"')[1].split(',')
        return round(float(fields[3] if market == "CN" else fields[6]), 2)
    except Exception:
        return None

def scrape_cn_hk_stock(market, code, cn_name):
    market_label = "A股(CN)" if market == "CN" else "港股(HK)"
    print(f"🇨🇳 [{market_label}通道] 正在抓取 {cn_name} ({code}) ...")
    price = get_sina_live_price(market, code)
    
    try:
        if market == "CN":
            mcap_yi, pe_val, ps_val = None, None, None
            try:
                mcap_df = ak.stock_zh_valuation_baidu(symbol=code, indicator="总市值", period="近一年")
                mcap_yi = round(float(mcap_df.iloc[-1]["value"]), 2)
            except Exception:
                pass
            try:
                pe_df = ak.stock_zh_valuation_baidu(symbol=code, indicator="市盈率(TTM)", period="近一年")
                pe_val = round(float(pe_df.iloc[-1]["value"]), 2)
            except Exception:
                pass
                
            fin_df = ak.stock_financial_abstract_ths(symbol=code, indicator="按报告期")
            latest_fin = fin_df.iloc[-1]
            
            def clean_pct(val):
                if pd.isna(val) or val is None or str(val) == "False":
                    return None
                m = re.search(r"[-+]?\d+(?:\.\d+)?", str(val))
                return round(float(m.group(0)), 2) if m else None
                
            return {
                "市场": market_label,
                "股票代码": f"{code}.SZ" if code.startswith(("0", "3")) else f"{code}.SH",
                "公司名称": cn_name,
                "最新股价": price,
                "市值(亿)": mcap_yi,
                "市盈率(PE)": pe_val,
                "市销率(PS)": ps_val,
                "营收增速(%)": clean_pct(latest_fin.get("营业总收入同比增长率")),
                "毛利率(%)": clean_pct(latest_fin.get("销售毛利率")),
                "营业利润率(%)": clean_pct(latest_fin.get("销售净利率")),
                "净利率(%)": clean_pct(latest_fin.get("销售净利率")),
                "ROE(%)": clean_pct(latest_fin.get("净资产收益率")),
            }
            
        elif market == "HK":
            hk_fin_df = ak.stock_financial_hk_analysis_indicator_em(symbol=code, indicator="报告期")
            latest_hk = hk_fin_df.iloc[0]
            
            hk_pe, hk_mcap = None, None
            try:
                hk_pe_df = ak.stock_hk_valuation_baidu(symbol=code, indicator="市盈率(TTM)", period="近一年")
                hk_pe = round(float(hk_pe_df.iloc[-1]["value"]), 2)
            except Exception:
                pass
            try:
                hk_mcap_df = ak.stock_hk_valuation_baidu(symbol=code, indicator="总市值", period="近一年")
                hk_mcap = round(float(hk_mcap_df.iloc[-1]["value"]), 2)
            except Exception:
                pass

            def safe_round(v):
                try:
                    return round(float(v), 2) if pd.notnull(v) else None
                except Exception:
                    return None

            return {
                "市场": market_label,
                "股票代码": f"{code}.HK",
                "公司名称": cn_name,
                "最新股价": price,
                "市值(亿)": hk_mcap,
                "市盈率(PE)": hk_pe,
                "市销率(PS)": None,
                "营收增速(%)": safe_round(latest_hk.get("OPERATE_INCOME_YOY")),
                "毛利率(%)": safe_round(latest_hk.get("GROSS_PROFIT_RATIO")),
                "营业利润率(%)": safe_round(latest_hk.get("NET_PROFIT_RATIO")),
                "净利率(%)": safe_round(latest_hk.get("NET_PROFIT_RATIO")),
                "ROE(%)": safe_round(latest_hk.get("ROE_AVG")),
            }
    except Exception:
        return None


# ------------------------------------------------------------------------------
# 主程序：全市场自动网罗多市场实体
# ------------------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 95)
    print("🚀 AlphaAgent 多市场全景穿透引擎（自动网罗 A+H 双资本市场实体）")
    print("=" * 95)
    
    user_query = input(
        "\n👉 请输入你想查的公司名称或代码（支持模糊输入，如输入【中国平安】将自动抓取 A 股和港股）：\n> "
    ).strip()
    
    if not user_query:
        stock_list = ["中国平安", "腾讯控股", "苹果"]
    else:
        stock_list = [s.strip() for s in user_query.replace("，", ",").split(",") if s.strip()]
        
    scraped_results = []
    for item in stock_list:
        # 获取该名称在全网所有命中的市场实体列表
        matched_entities = search_all_matched_stocks(item)
        print(f"\n🔍 针对输入【{item}】，全网共检索到 {len(matched_entities)} 个匹配实体：{matched_entities}")
        
        for market, code, cn_name in matched_entities:
            print(f"   -> 正在调度 [{market}] 市场通道抓取：{cn_name} ({code}) ...")
            if market == "US":
                card = scrape_us_stock(code, cn_name)
            else:
                card = scrape_cn_hk_stock(market, code, cn_name)
                
            if card:
                scraped_results.append(card)
            time.sleep(0.3)
            
    if scraped_results:
        df = pd.DataFrame(scraped_results)
        
        df["Rule_of_40得分"] = (df["营收增速(%)"].fillna(0) + df["营业利润率(%)"].fillna(0)).round(2)
        df["动态PEG"] = df.apply(
            lambda row: round(row["市盈率(PE)"] / row["营收增速(%)"], 2)
            if (pd.notnull(row["市盈率(PE)"]) and pd.notnull(row["营收增速(%)"]) and row["营收增速(%)"] > 0)
            else None,
            axis=1
        )
        
        df = df.sort_values(by="Rule_of_40得分", ascending=False)
        
        print("\n✅ 多市场全景穿透抓取与计算全部完成！对比表如下：")
        print("=" * 130)
        print(df.to_string(index=False))
        print("=" * 130)
        
        output_file = "SaaS_Peer_Comparison.xlsx"
        df.to_excel(output_file, index=False)
        print(f"\n📊 跨市场多维报表已保存至：{output_file}")