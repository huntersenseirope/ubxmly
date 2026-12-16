# =====================================================================
# 第2课（防伪响应加强版）：华尔街买方基本面分析师 Agent
# 修复：1. 拦截 "User Safety: safe" 等无效短响应  2. 修复底部语法报错
# =====================================================================

import os
from datetime import datetime
import pandas as pd
from openai import OpenAI

# ---------------------------------------------------------------------
# 1. OpenRouter 专用配置与高质量免费生成模型池
# ---------------------------------------------------------------------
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

# 精选真正具备深度长文撰写能力的免费大模型梯队
FREE_MODELS_POOL = [
    "deepseek/deepseek-chat-v3-0324:free",       # 首选：DeepSeek V3 免费版
    "deepseek/deepseek-r1:free",                 # 备选1：DeepSeek R1 深度推理版
    "qwen/qwen-2.5-72b-instruct:free",           # 备选2：阿里通义千问 72B 旗舰中文大模型
    "meta-llama/llama-3.3-70b-instruct:free",    # 备选3：Meta Llama 3.3 70B 旗舰模型
    "google/gemini-2.0-flash-exp:free",          # 备选4：Google Gemini 2.0 免费版
    "openrouter/free"                            # 兜底路由（已加防伪校验，遇到安全审查模型会自动跳过）
]


def run_fundamental_analyst_agent(excel_path):
    print(f"📂 [Agent 动作 1] 正在读取本地跨市场数据库：{excel_path} ...")
    if not os.path.exists(excel_path):
        print(f"   ❌ 错误：未找到 {excel_path}！请先运行一次 python 01_quant_data.py 生成报表。")
        return None

    df = pd.read_excel(excel_path)
    table_markdown = df.to_markdown(index=False)
    print("✅ 财务数据加载完毕！准备通过 OpenRouter 唤醒买方基本面分析师 Agent...\n")

    system_prompt = """
    你是一位在香港顶级买方机构（对冲基金/公募国际部）拥有 10 年经验的资深跨市场股票分析师（Equity Research Analyst）。
    你的任务是基于定量工程团队实时抓取并计算好的【跨市场同业财务与估值数据表】，撰写一份具备机构级洞察力的资产对比与配置简报。

    【核心铁律（防幻觉约束）】：
    1. 严禁凭空编造或自己心算任何财务数字！你引用的每一个最新股价、市值、PE、PB、营收增速、毛利率、ROE、Rule of 40 得分和动态 PEG，必须 100% 严格取自用户提供的表格。
    2. 跨市场与跨行业专业度：
       - 对美股科技/SaaS股（如英伟达、微软、苹果、拼多多），重点结合 Rule of 40、毛利率与动态 PEG 评估其增长质量与估值溢价；
       - 对 A+H 两地上市或金融/通信/周期/硬件股（如中国平安 A股 vs 港股、中国移动 A股 vs 港股、小米集团、圣农发展），请主动结合 A/H 股估值价差、金融/电信股低 PE 高股息逻辑或制造业周期属性进行分析，指出为什么不能简单套用 SaaS 的指标。
    3. 研报结构必须包含以下四个标准模块（使用 Markdown 标题）：
       - 🎯 **一、 跨市场核心投资结论（Executive Summary）**：直接点名当前性价比最高的首选标的（Top Pick）、A/H 股跨市场套利/配置建议，以及估值透支风险较高的标的。
       - 📊 **二、 增长动能与盈利护城河剖析（Growth & Profitability）**：对比表中各巨头的营收增速、毛利率、净利率与 ROE 差异，剖析谁具备真正的定价权。
       - 💰 **三、 估值安全边际矩阵（Valuation Matrix）**：结合市盈率(PE)、市净率(PB)与动态 PEG，评估各标的当前估值是否合理。
       - ⚠️ **四、 下一财报季买方核心追问（Key Catalysts & Risks）**：列出下阶段买方机构最需要跟踪的 2~3 个核心经营指标或风险点。
    4. 语言风格：专业、犀利、数据驱动，像真正的香港买方投委会（IC）内部备忘录，杜绝空洞套话。
    """

    today_str = datetime.now().strftime("%Y年%m月%d日")
    user_prompt = f"""
    【当前报告基准日期】：{today_str}

    以下是工程引擎刚刚从美股、港股、A股三大资本市场实时抓取并计算出的最新财务与估值对比表：

    {table_markdown}

    请立即按照你的买方分析框架，用中文出具一份详实的深度投研简报。
    请务必在报告最顶部按以下格式输出抬头：
    **致：** 投委会（IC）核心成员
    **发件人：** 资深跨市场股票分析师
    **日期：** {today_str}
    **主题：** 跨市场同业资产性价比评估与配置建议
    """

    client = OpenAI(
        api_key=API_KEY,
        base_url=BASE_URL,
        default_headers={
            "HTTP-Referer": "https://github.com/AlphaAgent-Workspace",
            "X-Title": "AlphaAgent_Equity_Research"
        }
    )

    for model_id in FREE_MODELS_POOL:
        print(f"🧠 [Agent 动作 2] 正在尝试调用模型 [{model_id}] 撰写研报 (约需 15-30 秒)...")
        try:
            response = client.chat.completions.create(
                model=model_id,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.2
            )
            report_content = (response.choices[0].message.content or "").strip()

            # 【关键修复】：拦截 "User Safety: safe" 等审核模型废话或过短的异常响应！
            if len(report_content) < 300 or "User Safety" in report_content:
                print(f"   ⚠️ 模型 [{model_id}] 返回了无效短响应 ({report_content[:40]}...)，已自动拦截并切换下一个模型...")
                continue

            print(f"   ✅ 模型 [{model_id}] 响应成功！（共生成 {len(report_content)} 字深度研报）")
            return report_content

        except Exception as e:
            print(f"   ⚠️ 免费模型 [{model_id}] 当前排队拥堵 ({e})，自动切换下一个免费模型...")

    print("❌ 所有免费模型通道均暂时繁忙，请间隔几秒后再试。")
    return None


if __name__ == "__main__":
    input_excel = "SaaS_Peer_Comparison.xlsx"
    final_report = run_fundamental_analyst_agent(input_excel)

    if final_report:
        print("\n" + "=" * 90)
        print(final_report)
        print("=" * 90)

        report_filename = "02_CrossMarket_Fundamental_Report.md"
        with open(report_filename, "w", encoding="utf-8") as f:
            f.write(final_report)
        print(f"\n🎉 研报已成功生成并落盘！请在左侧文件栏点击查看：{report_filename}")